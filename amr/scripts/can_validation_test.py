#!/usr/bin/env python3
"""IT-08 prüft den CAN-Empfang funktional. Verlust und Jitter bewertet T-10.

Automatisierte Pruefung aller CAN-Frames beider ESP32-Nodes.
Standalone ohne ROS2, nutzt python-can direkt auf SocketCAN.

Verwendung:
    python3 can_validation_test.py
    python3 can_validation_test.py --duration 60
    python3 can_validation_test.py --interface can0
"""

import argparse
import json
import math
import struct
import sys
import time
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import can

if TYPE_CHECKING or not __package__:
    import can_telemetry as telemetry
else:
    from . import can_telemetry as telemetry


# --- Hilfsfunktionen fuer Little-Endian-Dekodierung ---


def read_float32(data: bytes, offset: int) -> float:
    """float32 LE aus Bytes."""
    return struct.unpack_from("<f", data, offset)[0]


def read_int16(data: bytes, offset: int) -> int:
    """int16 LE aus Bytes."""
    return struct.unpack_from("<h", data, offset)[0]


def read_uint16(data: bytes, offset: int) -> int:
    """uint16 LE aus Bytes."""
    return struct.unpack_from("<H", data, offset)[0]


def decode_drive_heartbeat(data: bytes) -> dict:
    """Lies Statusbits, Neustartgrund und Laufzeit des Knotens."""
    flags = data[0]
    return {
        "encoder_ok": bool(flags & 0x01),
        "motor_ok": bool(flags & 0x02),
        "pid_active": bool(flags & 0x04),
        "bat_shutdown": bool(flags & 0x08),
        "core1_ok": bool(flags & 0x10),
        "failsafe": bool(flags & 0x20),
        "uptime_mod256": data[1],
        "reset_cause_raw": flags >> 6,
    }


def decode_sensor_heartbeat(data: bytes) -> dict:
    """Lies Statusbits, Neustartgrund und Laufzeit des Knotens."""
    flags = data[0]
    return {
        "imu_ok": bool(flags & 0x01),
        "ina260_ok": bool(flags & 0x02),
        "pca9685_ok": bool(flags & 0x04),
        "i2c_errors": read_uint16(data, 2),
        "servo_errors": read_uint16(data, 4),
        "servo_writes": read_uint16(data, 6),
        "bat_shutdown": bool(flags & 0x08),
        "core1_ok": bool(flags & 0x10),
        "uptime_mod256": data[1],
        "reset_cause_raw": flags >> 6,
    }


# Namen der Berichtsfelder bleiben für die bisherigen Leser stabil.
DECODERS: dict[int, dict[str, Any]] = {
    0x200: {
        "name": "Drive/OdomPos",
        "decode": lambda d: {
            "x_m": round(read_float32(d, 0), 4),
            "y_m": round(read_float32(d, 4), 4),
        },
    },
    0x201: {
        "name": "Drive/OdomHeading",
        "decode": lambda d: {
            "theta_rad": round(read_float32(d, 0), 4),
            "v_ms": round(read_float32(d, 4), 4),
        },
    },
    0x210: {
        "name": "Drive/Encoder",
        "decode": lambda d: {
            "left_rads": round(read_float32(d, 0), 3),
            "right_rads": round(read_float32(d, 4), 3),
        },
    },
    0x220: {
        "name": "Drive/MotorPWM",
        "decode": lambda d: {"left": read_int16(d, 0), "right": read_int16(d, 2)},
    },
    0x2F0: {
        "name": "Drive/Heartbeat",
        "decode": decode_drive_heartbeat,
    },
    0x110: {
        "name": "Sensor/Range",
        "decode": lambda d: {"range_m": round(read_float32(d, 0), 3)},
    },
    0x120: {
        "name": "Sensor/Cliff",
        "decode": lambda d: {"cliff": bool(d[0])},
    },
    0x130: {
        "name": "Sensor/IMU_Accel",
        "decode": telemetry.decode_imu,
    },
    0x131: {
        "name": "Sensor/IMU_Heading",
        "decode": lambda d: {"heading_rad": round(read_float32(d, 0), 4)},
    },
    0x140: {
        "name": "Sensor/Battery",
        "decode": lambda d: {
            "voltage_mv": read_uint16(d, 0),
            "current_ma": read_int16(d, 2),
            "power_mw": read_uint16(d, 4),
        },
    },
    0x141: {
        "name": "Sensor/BatShutdown",
        "decode": lambda d: {"shutdown": bool(d[0])},
    },
    0x1F0: {
        "name": "Sensor/Heartbeat",
        "decode": decode_sensor_heartbeat,
    },
}


def expected_frames(profile: str) -> dict[int, dict[str, Any]]:
    """Ordne jedem periodischen Frame die passende Funktion für IT-08 zu."""
    return {
        frame_id: {
            **DECODERS[frame_id],
            "dlc": spec.dlc,
            "node": spec.node,
            "rate_hz": 1000 / spec.period_ms,
            "can_trigger": spec.can_trigger,
        }
        for frame_id, spec in telemetry.frame_specs(profile).items()
    }


EXPECTED = expected_frames(telemetry.CURRENT)


def collect_frames(
    bus: "can.BusABC", duration_s: int
) -> tuple[dict[int, list[float]], dict[int, bytes], int]:
    """Sammelt CAN-Frames fuer die angegebene Dauer."""
    frames: dict[int, list[float]] = defaultdict(list)
    last_data: dict[int, bytes] = {}
    t_start = time.monotonic()
    t_next_status = t_start + 5

    print(f"Aufnahme laeuft ({duration_s}s)...")
    while True:
        elapsed = time.monotonic() - t_start
        if elapsed >= duration_s:
            break
        if time.monotonic() >= t_next_status:
            total = sum(len(v) for v in frames.values())
            ids = len(frames)
            print(f"  {elapsed:.0f}s: {total} Frames, {ids} IDs")
            t_next_status += 5

        msg = bus.recv(timeout=0.1)
        if time.monotonic() - t_start >= duration_s:
            break
        if msg and not (msg.is_error_frame or msg.is_remote_frame or msg.is_extended_id):
            frames[msg.arbitration_id].append(time.monotonic())
            # Ein später gültiger Frame darf eine ungültige Länge nicht verdecken.
            spec = EXPECTED.get(msg.arbitration_id)
            if spec and (msg.dlc != spec["dlc"] or len(msg.data) != msg.dlc):
                last_data[msg.arbitration_id] = b""
            elif last_data.get(msg.arbitration_id) != b"":
                last_data[msg.arbitration_id] = bytes(msg.data)

    total = sum(len(v) for v in frames.values())
    print(f"Aufnahme beendet: {total} Frames, {len(frames)} IDs\n")
    return frames, last_data, duration_s


def _rate_status(count: int, expected_count: float, can_trigger: bool) -> str:
    """Warne bei über 1 % Minderempfang außerhalb der Rundung am Fensterrand."""
    if count == 0:
        return "FAIL"
    if count < math.floor(expected_count) * 0.99:
        return "WARN"
    if not can_trigger and count > math.ceil(expected_count) * 1.25:
        return "WARN"
    return "PASS"


def _decode_sample(spec: dict, data: bytes, can_id: int, results: dict) -> None:
    """Dekodiert einen Frame und speichert Wert + Heartbeat."""
    id_hex = f"0x{can_id:03X}"
    try:
        if len(data) != spec["dlc"]:
            raise ValueError(f"Nutzdaten fehlen oder Länge ungleich {spec['dlc']} Bytes")
        decoded = spec["decode"](data)
        if any(isinstance(value, float) and not math.isfinite(value) for value in decoded.values()):
            raise ValueError("Nicht endlicher Messwert")
        results["sample_values"][id_hex] = decoded
        if can_id == 0x2F0:
            results["heartbeats"]["drive"] = decoded
        elif can_id == 0x1F0:
            results["heartbeats"]["sensor"] = decoded
    except (ValueError, struct.error) as e:
        results["frame_rates"][id_hex]["status"] = "FAIL"
        results["sample_values"][id_hex] = {"error": str(e)}


def analyze(
    frames: dict[int, list[float]],
    last_data: dict[int, bytes],
    duration_s: int,
    profile: str = telemetry.CURRENT,
) -> dict:
    """Prüfe die Empfangsfunktion je ID, ohne eine G1-Freigabe abzuleiten.

    Args:
        frames: Empfangszeiten je Kennung in Sekunden auf der monotonen Host-Uhr.
        last_data: Letzte Nutzdaten je ID, leer bei fehlerhafter Länge.
        duration_s: Tatsächliche positive Messdauer in Sekunden.
        profile: Dokumentiertes Firmwarepaar.

    Returns:
        Funktionsbericht mit getrennten Einzelurteilen und Stichproben.
    """
    if duration_s <= 0:
        raise ValueError("Die Messdauer muss positiv sein")
    specs = expected_frames(profile)
    results: dict = {
        "timestamp": datetime.now(UTC).isoformat(),
        "test": "can_validation",
        "schema_version": 2,
        "scope": "IT-08",
        "firmware_profile": profile,
        "duration_s": duration_s,
        "total_frames": sum(len(v) for v in frames.values()),
        "frame_rates": {},
        "heartbeats": {"drive": None, "sensor": None},
        "sample_values": {},
        "missing_ids": [],
        "nodes": {
            node: {
                "ids_expected": sum(spec["node"] == node for spec in specs.values()),
                "ids_received": 0,
                "status": "MISSING",
            }
            for node in ("drive", "sensor")
        },
        "overall_status": "PASS",
    }

    for can_id, spec in specs.items():
        id_hex = f"0x{can_id:03X}"
        count = len(frames.get(can_id, []))
        rate_hz: float = spec["rate_hz"]
        actual_hz = count / duration_s if duration_s > 0 else 0.0
        status = _rate_status(count, rate_hz * duration_s, spec["can_trigger"])

        results["frame_rates"][id_hex] = {
            "name": spec["name"],
            "expected_hz": rate_hz,
            "actual_hz": round(actual_hz, 1),
            "count": count,
            "status": status,
        }

        if count > 0:
            results["nodes"][spec["node"]]["ids_received"] += 1
        if count == 0 and rate_hz > 0:
            results["missing_ids"].append(id_hex)
        if count:
            _decode_sample(spec, last_data.get(can_id, b""), can_id, results)

    # Node-Status bestimmen
    for _node_name, node_info in results["nodes"].items():
        received = node_info["ids_received"]
        expected = node_info["ids_expected"]
        if received == 0:
            node_info["status"] = "MISSING"
        elif received < expected:
            node_info["status"] = "PARTIAL"
        else:
            node_info["status"] = "OK"

    if any(row["status"] == "FAIL" for row in results["frame_rates"].values()):
        results["overall_status"] = "FAIL"
    elif any(r["status"] == "WARN" for r in results["frame_rates"].values()):
        results["overall_status"] = "WARN"

    return results


def print_report(results: dict) -> None:
    """Gibt den Testbericht auf der Konsole aus."""
    print("=" * 70)
    print(f"IT-08 Funktionsprüfung {results['firmware_profile']} · Verlustprüfung separat mit T-10")
    print(f"Zeitpunkt: {results['timestamp']}")
    print(f"Dauer: {results['duration_s']}s, Gesamt: {results['total_frames']} Frames")
    print("=" * 70)

    # Frame-Raten-Tabelle
    print(f"\n{'ID':<8} {'Name':<22} {'Soll':>6} {'Ist':>6} {'Count':>6} {'Status':>6}")
    print("-" * 58)
    for id_hex, info in sorted(results["frame_rates"].items()):
        marker = {
            "PASS": " OK",
            "WARN": " !!",
            "FAIL": " XX",
            "OK": " --",
        }.get(info["status"], "")
        print(
            f"{id_hex:<8} {info['name']:<22} {info['expected_hz']:>5}Hz "
            f"{info['actual_hz']:>5}Hz {info['count']:>5} {marker}"
        )

    # Heartbeats
    print("\n--- Heartbeats ---")
    for node_name in ["drive", "sensor"]:
        hb = results["heartbeats"].get(node_name)
        if hb:
            print(f"  {node_name.capitalize()}: {hb}")
        else:
            print(f"  {node_name.capitalize()}: NICHT EMPFANGEN")

    # Node-Status
    print("\n--- Node-Status ---")
    for node_name, info in results["nodes"].items():
        print(
            f"  {node_name.capitalize()}: {info['status']} "
            f"({info['ids_received']}/{info['ids_expected']} IDs)"
        )

    # Sample-Werte
    if results["sample_values"]:
        print("\n--- Letzte Werte ---")
        for id_hex, vals in sorted(results["sample_values"].items()):
            if id_hex not in ("0x2F0", "0x1F0"):  # Heartbeats schon oben
                print(f"  {id_hex}: {vals}")

    # Fehlende IDs
    if results["missing_ids"]:
        print(f"\n--- FEHLEND: {', '.join(results['missing_ids'])} ---")

    # Gesamtergebnis
    status = results["overall_status"]
    print(f"\n{'=' * 70}")
    print(f"ERGEBNIS: {status}")
    print(f"{'=' * 70}")


def main() -> None:
    """Lies passiv auf SocketCAN und schreibe das Ergebnis der Funktionsprüfung."""
    try:
        import can
    except ImportError:
        sys.exit("Für die Aufnahme fehlt python-can.")
    parser = argparse.ArgumentParser(description="CAN-Bus Validierungstest (AMR)")
    parser.add_argument(
        "--duration", type=int, default=30, help="Aufnahmedauer in Sekunden (default: 30)"
    )
    parser.add_argument(
        "--interface", type=str, default="can0", help="SocketCAN Interface (default: can0)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="can_results.json",
        help="JSON-Ausgabedatei (default: can_results.json)",
    )
    parser.add_argument("--profile", choices=telemetry.PROFILES, default=telemetry.CURRENT)
    args = parser.parse_args()
    if args.duration <= 0:
        parser.error("Die Dauer muss positiv sein")

    try:
        bus = can.Bus(interface="socketcan", channel=args.interface)
    except OSError as e:
        print(f"FEHLER: {e}")
        print("Prueftipps:")
        print("  - dtoverlay=mcp2515-can0 in /boot/firmware/config.txt?")
        print("  - sudo ip link set can0 up type can bitrate 1000000")
        sys.exit(1)

    try:
        frames, last_data, duration = collect_frames(bus, args.duration)
        results = analyze(frames, last_data, duration, args.profile)
        print_report(results)

        # JSON speichern
        out_path = Path(args.output)
        out_path.write_text(json.dumps(results, indent=2, ensure_ascii=False))
        print(f"\nJSON gespeichert: {out_path.resolve()}")
    finally:
        bus.shutdown()

    sys.exit(0 if results["overall_status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
