#!/usr/bin/env python3
"""Phase-5-Validierung: Bedien- und Leitstandsebene.

Automatisierte Tests fuer Dashboard-Latenz, Telemetrie-Vollstaendigkeit,
Deadman-Timer, Audio-Feedback und historischer Nullbefehlstest (P5.5).

Voraussetzung:
  - Stack mit use_dashboard:=True use_cliff_safety:=True use_audio:=True
  - Roboter auf ebenem Boden, kein Hindernis < 80 mm

Verwendung:
    cd /amr_scripts && python3 dashboard_latency_test.py --output /ros2_ws/build/my_bot/my_bot/
"""

import argparse
import asyncio
import json
import math
import os
import queue
import statistics
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from std_msgs.msg import String

# Dieselben Quellen laufen direkt im Skriptordner und über den ROS-Paketeinstieg.
if TYPE_CHECKING or not __package__:
    import validation_results as validation

    import amr_utils as utils
else:
    from my_bot import amr_utils as utils
    from my_bot import validation_results as validation

ANSI_GREEN = utils.ANSI_GREEN
ANSI_RED = utils.ANSI_RED
ANSI_BOLD = utils.ANSI_BOLD
ANSI_RESET = utils.ANSI_RESET
ANSI_CYAN = utils.ANSI_CYAN

try:
    import websockets
except ImportError:
    websockets = None

# ---------------------------------------------------------------------------
# Akzeptanzkriterien
# ---------------------------------------------------------------------------
MAX_LATENCY_MS = 300
RESPONSE_TIMEOUT_MS = 500
PROBE_PERIOD_S = 0.1
PHASE_TESTS = (
    "cmd_vel_latenz",
    "telemetrie_vollstaendigkeit",
    "deadman_timer",
    "audio_feedback",
    "notaus",
)
DEADMAN_STOPP_MAX_MS = 500.0
DEADMAN_LAEUFE = 10
DEADMAN_FAHRT_S = 0.5  # Fahrzeit je Lauf
DEADMAN_TIMEOUT_MS = 300.0  # wie DEADMAN_TIMEOUT_S in dashboard_bridge.py
NOTAUS_STOPP_MAX_MS = 100.0
AUDIO_KEYS = ["startup", "nav_start", "nav_reached", "cliff_alarm"]
PFLICHT_BROADCASTS = {
    "telemetry": 8.0,
    "system": 0.5,
    "nav_status": 0.5,
    "sensor_status": 1.0,
    "audio_status": 1.0,
}
TELEMETRIE_DAUER_S = 30
COMMAND_SPEED_MPS = 0.05


class DashboardTestNode(Node):
    """ROS2-Node mit Subscribern fuer /cmd_vel und /audio/play."""

    def __init__(self):
        super().__init__("dashboard_latency_test")
        self.cmd_vel_queue: queue.Queue[tuple[float, float, float]] = queue.Queue()
        self.audio_received = []
        self.audio_lock = threading.Lock()

        self.sub_cmd_vel = self.create_subscription(Twist, "/cmd_vel", self._cmd_vel_cb, 10)
        self.sub_audio = self.create_subscription(String, "/audio/play", self._audio_cb, 10)

    def _cmd_vel_cb(self, msg):
        self.cmd_vel_queue.put((time.monotonic(), msg.linear.x, msg.angular.z))

    def _audio_cb(self, msg):
        with self.audio_lock:
            self.audio_received.append(msg.data)


def _percentile(data, pct):
    """Berechnet das Perzentil (0-100) einer sortierten Liste."""
    if not data:
        return 0.0
    k = (len(data) - 1) * pct / 100.0
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return data[int(k)]
    return data[f] * (c - k) + data[c] * (k - f)


def evaluate_latency(
    sent_at_ns: dict[float, int], replies: list[tuple[float, float, float]], samples: int
) -> dict:
    """Prüfe für FA-13 jede Anforderung und ihren ersten eindeutigen Empfang.

    Args:
        sent_at_ns: Monotone Sendezeit je einmaligem Sollwert in m/s.
        replies: Empfangszeit in monotonen Sekunden, Geschwindigkeit in m/s und Gierrate in rad/s.
        samples: Vor dem Lauf festgelegte Zahl der Anforderungen.

    Returns:
        Urteil, vollständige Zuordnungsdiagnose und Laufzeiten in Millisekunden.
    """
    received: dict[float, int] = {}
    duplicates = unmatched = 0
    for received_at_s, velocity_x_mps, yaw_rate_radps in replies:
        # Sicherheitsstopps tragen keine Kennung und sind keine Antwort auf eine Fahrt.
        if velocity_x_mps == 0.0 and yaw_rate_radps == 0.0:
            continue
        if (
            velocity_x_mps not in sent_at_ns
            or yaw_rate_radps != 0.0
            or not math.isfinite(received_at_s)
        ):
            unmatched += 1
            continue
        latency_ns = round(received_at_s * 1_000_000_000) - sent_at_ns[velocity_x_mps]
        if latency_ns < 0:
            unmatched += 1
        elif velocity_x_mps in received:
            duplicates += 1
        else:
            received[velocity_x_mps] = latency_ns
    missing = len(sent_at_ns) - len(received)
    late = sum(value >= RESPONSE_TIMEOUT_MS * 1_000_000 for value in received.values())
    latencies_ms = sorted(value / 1_000_000 for value in received.values())
    max_latency_ms = max(latencies_ms, default=None)
    complete = (
        samples > 0
        and len(sent_at_ns) == samples
        and not (missing or duplicates or unmatched or late)
    )
    passed = complete and max_latency_ms is not None and max_latency_ms < MAX_LATENCY_MS
    return {
        "name": "cmd_vel_latenz",
        "result": "PASS" if passed else "FAIL",
        "complete": complete,
        "metrics": {
            "samples": len(received),
            "expected": samples,
            "missing": missing,
            "timeouts": missing + late,
            "late": late,
            "duplicates": duplicates,
            "unmatched": unmatched,
            "avg_ms": statistics.fmean(latencies_ms) if latencies_ms else None,
            "p95_ms": _percentile(latencies_ms, 95) if latencies_ms else None,
            "max_ms": max_latency_ms,
            "min_ms": min(latencies_ms, default=None),
            "measurements": [
                {
                    "velocity_x_mps": velocity_x_mps,
                    "sent_at_ns": stamp_ns,
                    "latency_ms": received[velocity_x_mps] / 1_000_000
                    if velocity_x_mps in received
                    else None,
                }
                for velocity_x_mps, stamp_ns in sent_at_ns.items()
            ],
        },
        "kriterien": {
            "max_ms_exclusive": MAX_LATENCY_MS,
            "response_timeout_ms": RESPONSE_TIMEOUT_MS,
        },
    }


def _drain_commands(node: DashboardTestNode) -> list[tuple[float, float, float]]:
    """Entnimm alle bis zum Beobachtungsende eingegangenen Befehle in Empfangsfolge."""
    replies = []
    while True:
        try:
            replies.append(node.cmd_vel_queue.get_nowait())
        except queue.Empty:
            return replies


async def measure_command_latency(ws_url: str, node: DashboardTestNode, samples: int = 100) -> dict:
    """Messe für IT-09 vom WebSocket-Versand bis zum zugehörigen Twist auf /cmd_vel.

    Args:
        ws_url: Adresse der zu prüfenden Dashboard-Bridge.
        node: Beobachter am Ausgang der Sicherheitslogik.
        samples: Anzahl eindeutig unterscheidbarer Fahrbefehle.

    Returns:
        Ergebnis von Test 5.1 einschließlich fehlender und verspäteter Antworten.
    """
    if samples <= 0:
        return evaluate_latency({}, [], samples)
    sent_at_ns: dict[float, int] = {}
    stop = json.dumps({"op": "cmd_vel", "linear_x": 0.0, "angular_z": 0.0})
    heartbeat = json.dumps({"op": "heartbeat"})
    async with websockets.connect(ws_url) as ws:
        await ws.send(stop)
        await asyncio.sleep(0.5)
        _drain_commands(node)
        try:
            for index in range(samples):
                # Twist hat keine Sequenznummer. Der unverändert weitergereichte Sollwert
                # identifiziert den Befehl im isolierten Prüflauf, ohne das Format zu ändern.
                velocity_x_mps = COMMAND_SPEED_MPS * (0.8 + 0.2 * index / samples)
                payload = json.dumps(
                    {"op": "cmd_vel", "linear_x": velocity_x_mps, "angular_z": 0.0}
                )
                sent_at_ns[velocity_x_mps] = time.monotonic_ns()
                await ws.send(payload)
                await ws.send(heartbeat)
                await asyncio.sleep(PROBE_PERIOD_S)
        finally:
            await ws.send(stop)
        # Auch die letzte Antwort und Nachläufer erfassen, während der Stopp bereits gilt.
        await asyncio.sleep(RESPONSE_TIMEOUT_MS / 1000)
    outcome = evaluate_latency(sent_at_ns, _drain_commands(node), samples)
    metrics = outcome["metrics"]
    maximum = f"{metrics['max_ms']} ms" if metrics["max_ms"] is not None else "fehlt"
    status = outcome["result"] if outcome["complete"] else "UNVOLLSTÄNDIG"
    node.get_logger().info(
        f"IT-09 5.1 · {status} · Maximum {maximum}, "
        f"{metrics['samples']}/{samples} Antworten, {metrics['timeouts']} Zeitüberschreitungen, "
        f"{metrics['missing']} fehlend, {metrics['late']} verspätet, "
        f"{metrics['duplicates']} doppelt, {metrics['unmatched']} fremd"
    )
    return outcome


async def test_telemetrie_vollstaendigkeit(ws_url, node):
    """Test 5.2: Telemetrie-Vollstaendigkeit (alle Pflicht-Broadcasts)."""
    node.get_logger().info(f"Test 5.2: Telemetrie-Vollstaendigkeit ({TELEMETRIE_DAUER_S} s)...")

    op_counts: dict[str, int] = {}
    op_first_time = {}

    async with websockets.connect(ws_url) as ws:
        t_start = time.monotonic()
        deadline = t_start + TELEMETRIE_DAUER_S

        while time.monotonic() < deadline:
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=1.0)
                msg = json.loads(raw)
                op = msg.get("op", "unknown")
                now = time.monotonic()
                op_counts[op] = op_counts.get(op, 0) + 1
                if op not in op_first_time:
                    op_first_time[op] = now
            except TimeoutError:
                continue

    elapsed = time.monotonic() - t_start if "t_start" in dir() else TELEMETRIE_DAUER_S
    elapsed = max(elapsed, 1.0)

    # Raten berechnen
    raten = {}
    for op, count in op_counts.items():
        raten[f"{op}_hz"] = round(count / elapsed, 1)

    # Pflicht-Typen pruefen
    empfangen = 0
    details = {}
    for pflicht_op, min_hz in PFLICHT_BROADCASTS.items():
        count = op_counts.get(pflicht_op, 0)
        hz = count / elapsed
        ok = hz >= min_hz * 0.5  # 50% des Soll-Werts als Minimum
        if ok:
            empfangen += 1
        details[pflicht_op] = {"count": count, "hz": round(hz, 1), "min_hz": min_hz, "ok": ok}

    erwartet = len(PFLICHT_BROADCASTS)
    passed = empfangen >= erwartet
    result_str = "PASS" if passed else "FAIL"

    node.get_logger().info(
        f"  Pflicht-Broadcasts: {empfangen}/{erwartet}, "
        f"Gesamt-Typen: {len(op_counts)} -> {result_str}"
    )
    for op, d in details.items():
        status = "OK" if d["ok"] else "FEHLT"
        node.get_logger().info(f"    {op}: {d['hz']} Hz (min {d['min_hz']} Hz) [{status}]")

    return {
        "name": "telemetrie_vollstaendigkeit",
        "result": result_str,
        "metrics": {
            "empfangen": empfangen,
            "erwartet": erwartet,
            "raten": raten,
            "details": details,
        },
        "kriterien": {"pflicht_typen": erwartet},
    }


async def _deadman_lauf(ws, node):
    """Ein Lauf: fahren, verstummen, Zeit bis zum Null-Twist messen.

    Die Zeit zaehlt ab dem Senden des letzten Lebenszeichens (Heartbeat). Liefert
    (Zeit in ms, None) oder (None, Grund), wenn der Lauf nicht gilt.
    """
    t_letztes = time.monotonic()
    t_ende = t_letztes + DEADMAN_FAHRT_S
    while True:
        await ws.send(
            json.dumps({"op": "cmd_vel", "linear_x": COMMAND_SPEED_MPS, "angular_z": 0.0})
        )
        t_letztes = time.monotonic()
        await ws.send(json.dumps({"op": "heartbeat"}))
        if t_letztes >= t_ende:
            break
        await asyncio.sleep(0.1)

    # Aeltere Nachrichten verwerfen, danach nichts mehr senden
    letzte = None
    while not node.cmd_vel_queue.empty():
        try:
            letzte = node.cmd_vel_queue.get_nowait()
        except queue.Empty:
            break
    if letzte is None or abs(letzte[1]) < 0.001:
        return None, "kein Fahrbefehl auf /cmd_vel (Vorwaertsfahrt gesperrt?)"

    while time.monotonic() < t_letztes + 2.0:
        try:
            t_recv, lin_x, ang_z = node.cmd_vel_queue.get_nowait()
        except queue.Empty:
            await asyncio.sleep(0.002)
            continue
        if abs(lin_x) < 0.001 and abs(ang_z) < 0.001 and t_recv > t_letztes:
            stopp_ms = (t_recv - t_letztes) * 1000.0
            if stopp_ms < DEADMAN_TIMEOUT_MS:
                return None, f"Stopp nach {stopp_ms:.1f} ms stammt nicht vom Deadman"
            return stopp_ms, None
    return None, "kein Stopp-Twist empfangen"


async def test_deadman_timer(ws_url, node):
    """Test 5.3: Deadman-Timer — Stopp nach dem letzten Lebenszeichen, groesster Wert zaehlt."""
    node.get_logger().info(f"Test 5.3: Deadman-Timer ({DEADMAN_LAEUFE} Laeufe)...")

    gemessen, fehler = [], []
    async with websockets.connect(ws_url) as ws:
        for lauf in range(DEADMAN_LAEUFE):
            stopp_ms, grund = await _deadman_lauf(ws, node)
            if grund is None:
                gemessen.append(stopp_ms)
            else:
                fehler.append(f"Lauf {lauf + 1}: {grund}")
            # Pause ungleich dem Pruefraster, damit die Laeufe verschiedene Phasen treffen
            await asyncio.sleep(0.5 + 0.037 * lauf)

    kriterien = {"stopp_ms_max": DEADMAN_STOPP_MAX_MS, "laeufe": DEADMAN_LAEUFE}
    if fehler:
        node.get_logger().info(f"  Deadman-Stopp: {'; '.join(fehler)} -> FAIL")
        return {
            "name": "deadman_timer",
            "result": "FAIL",
            "metrics": {
                "fehler": "; ".join(fehler),
                "stopp_ms_laeufe": [round(z, 1) for z in gemessen],
            },
            "kriterien": kriterien,
        }

    stopp_ms = max(gemessen)
    result = {
        "name": "deadman_timer",
        "result": "PASS" if stopp_ms < DEADMAN_STOPP_MAX_MS else "FAIL",
        "metrics": {
            "stopp_ms": round(stopp_ms, 1),  # groesster Wert
            "stopp_ms_median": round(statistics.median(gemessen), 1),
            "stopp_ms_laeufe": [round(z, 1) for z in gemessen],
        },
        "kriterien": kriterien,
    }
    node.get_logger().info(
        f"  Deadman-Stopp: hoechstens {stopp_ms:.1f} ms, "
        f"Median {statistics.median(gemessen):.1f} ms -> {result['result']}"
    )
    return result


async def test_audio_feedback(ws_url, node):
    """Test 5.4: Audio-Feedback — 4 Sound-Keys auf /audio/play."""
    node.get_logger().info("Test 5.4: Audio-Feedback...")

    with node.audio_lock:
        node.audio_received.clear()

    async with websockets.connect(ws_url) as ws:
        for key in AUDIO_KEYS:
            await ws.send(json.dumps({"op": "audio_play", "sound_key": key}))
            node.get_logger().info(f"  Sende: {key}")
            await asyncio.sleep(2.5)  # Warten auf Wiedergabe

    # Pruefen
    await asyncio.sleep(0.5)
    with node.audio_lock:
        received = list(node.audio_received)

    empfangen_keys = [k for k in AUDIO_KEYS if k in received]
    empfangen = len(empfangen_keys)
    passed = empfangen >= len(AUDIO_KEYS)
    result_str = "PASS" if passed else "FAIL"

    node.get_logger().info(f"  Audio-Keys empfangen: {empfangen}/{len(AUDIO_KEYS)} -> {result_str}")

    return {
        "name": "audio_feedback",
        "result": result_str,
        "metrics": {
            "empfangen": empfangen,
            "erwartet": len(AUDIO_KEYS),
            "keys": empfangen_keys,
        },
        "kriterien": {"keys_min": len(AUDIO_KEYS)},
    }


async def test_notaus(ws_url, node):
    """Prüfe für P5.5 fünf manuelle Nullbefehle. Der STOP-Button sendet stattdessen estop."""
    node.get_logger().info("Test 5.5: Fünf Nullbefehle (historischer Test ohne estop)...")

    # Queue leeren
    while not node.cmd_vel_queue.empty():
        try:
            node.cmd_vel_queue.get_nowait()
        except queue.Empty:
            break

    async with websockets.connect(ws_url) as ws:
        # Fahrt starten
        for _ in range(20):  # 2 s bei 10 Hz
            await ws.send(
                json.dumps(
                    {
                        "op": "cmd_vel",
                        "linear_x": COMMAND_SPEED_MPS,
                        "angular_z": 0.0,
                    }
                )
            )
            await ws.send(json.dumps({"op": "heartbeat"}))
            await asyncio.sleep(0.1)

        # Queue leeren — nur ab jetzt zaehlt
        while not node.cmd_vel_queue.empty():
            try:
                node.cmd_vel_queue.get_nowait()
            except queue.Empty:
                break

        # Historische P5-Sequenz für die Vergleichbarkeit der Messprotokolle.
        t_notaus = time.monotonic()
        for _ in range(5):
            await ws.send(json.dumps({"op": "cmd_vel", "linear_x": 0.0, "angular_z": 0.0}))
            await ws.send(json.dumps({"op": "heartbeat"}))

        # Warte auf Null-Twist auf /cmd_vel
        deadline = t_notaus + 1.0
        stopp_ms = None
        while time.monotonic() < deadline:
            try:
                t_recv, lin_x, ang_z = node.cmd_vel_queue.get(timeout=0.01)
                if abs(lin_x) < 0.001 and abs(ang_z) < 0.001 and t_recv >= t_notaus:
                    stopp_ms = (t_recv - t_notaus) * 1000.0
                    break
            except queue.Empty:
                pass

    if stopp_ms is None:
        result = {
            "name": "notaus",
            "result": "FAIL",
            "metrics": {"fehler": "Kein Stopp-Twist empfangen"},
            "kriterien": {"stopp_ms_max": NOTAUS_STOPP_MAX_MS},
        }
    else:
        passed = stopp_ms < NOTAUS_STOPP_MAX_MS
        result = {
            "name": "notaus",
            "result": "PASS" if passed else "FAIL",
            "metrics": {"stopp_ms": round(stopp_ms, 1)},
            "kriterien": {"stopp_ms_max": NOTAUS_STOPP_MAX_MS},
        }

    node.get_logger().info(
        f"  P5.5 bis Null-Twist: {stopp_ms:.1f} ms -> {result['result']}"
        if stopp_ms
        else "  P5.5 bis Null-Twist: TIMEOUT -> FAIL"
    )
    return result


async def run_all_tests(ws_url, node, samples):
    """Fuehrt alle 5 Tests sequenziell aus."""
    tests = []

    tests.append(await measure_command_latency(ws_url, node, samples))
    await asyncio.sleep(2.0)

    tests.append(await test_telemetrie_vollstaendigkeit(ws_url, node))
    await asyncio.sleep(2.0)

    tests.append(await test_deadman_timer(ws_url, node))
    await asyncio.sleep(2.0)

    tests.append(await test_audio_feedback(ws_url, node))
    await asyncio.sleep(2.0)

    tests.append(await test_notaus(ws_url, node))

    return tests


def evaluate_dashboard(tests: list[dict]) -> dict:
    """Verlange alle fünf Teiltests in der vorgesehenen Reihenfolge und die Zuordnung in 5.1."""
    complete = tuple(test.get("name") for test in tests) == PHASE_TESTS and all(
        test.get("complete", test["name"] != "cmd_vel_latenz") is True
        and test.get("result") in ("PASS", "FAIL")
        for test in tests
    )
    return {
        "test_name": "dashboard_phase5",
        "timestamp": datetime.now().isoformat(),
        "tests": tests,
        **validation.result_fields(complete, all(test.get("result") == "PASS" for test in tests)),
    }


def print_summary(report: dict) -> None:
    """Zeige Teilurteile und Gesamturteil aus demselben IT-09-Bericht wie im JSON."""
    print()
    print("=" * 60)
    print(f"  {ANSI_BOLD}Phase 5: Bedien- und Leitstandsebene{ANSI_RESET}")
    print("=" * 60)
    for test in report["tests"]:
        name = test["name"]
        result = test["result"]
        color = ANSI_GREEN if result == "PASS" else ANSI_RED
        metrics_str = ""
        metrics = test.get("metrics", {})
        if "avg_ms" in metrics:
            metrics_str = (
                f"max={metrics['max_ms']} ms, Mittel={metrics['avg_ms']} ms, p95={metrics['p95_ms']} ms, "
                f"fehlend={metrics['missing']}, Timeout={metrics['timeouts']}, spät={metrics['late']}, "
                f"doppelt={metrics['duplicates']}, fremd={metrics['unmatched']}"
            )
        elif "stopp_ms" in metrics:
            metrics_str = f"{metrics['stopp_ms']} ms"
        elif "empfangen" in metrics and "erwartet" in metrics:
            metrics_str = f"{metrics['empfangen']}/{metrics['erwartet']}"
        print(f"  {name:30s} {color}{ANSI_BOLD}{result}{ANSI_RESET}  {metrics_str}")
    print("=" * 60)
    if report["all_passed"]:
        print(f"  {ANSI_GREEN}{ANSI_BOLD}PHASE 5: PASS{ANSI_RESET}")
    else:
        reason = " (UNVOLLSTÄNDIG)" if not report["complete"] else ""
        print(f"  {ANSI_RED}{ANSI_BOLD}PHASE 5: FAIL{reason}{ANSI_RESET}")
    print("=" * 60)


def write_results(tests: list[dict], output_dir: str | None) -> bool:
    """Sichere das IT-09-Gesamturteil auch bei abgebrochener Messung.

    Args:
        tests: Vollständige oder abgebrochene Reihe der fünf Teiltests.
        output_dir: Zielverzeichnis, standardmäßig der Skriptordner.

    Returns:
        Wahr genau dann, wenn die Gesamtausgabe PASS meldet.
    """
    report = evaluate_dashboard(tests)
    print_summary(report)
    path = Path(output_dir or os.path.dirname(os.path.abspath(__file__))) / "dashboard_results.json"
    validation.write_report(path, report)
    print(f"Ergebnisse in {path}")
    return bool(report["all_passed"])


def main() -> None:
    """Starte IT-09 und signalisiere jeden fehlenden Nachweis mit einem Fehlercode."""
    parser = argparse.ArgumentParser(
        description="Phase-5-Validierung: Dashboard-Latenz und Telemetrie"
    )
    parser.add_argument("--output", default=None, help="Ausgabeverzeichnis fuer JSON")
    parser.add_argument("--ws-url", default="ws://localhost:9090", help="WebSocket-URL")
    parser.add_argument("--samples", type=int, default=100, help="Anzahl Latenz-Messungen")
    args = parser.parse_args()
    if args.samples <= 0 or websockets is None:
        print("Positive Stichprobengröße und WebSocket-Modul erforderlich.")
        write_results([], args.output)
        raise SystemExit(1)

    print()
    print("*" * 60)
    print(f"  {ANSI_BOLD}AMR Phase 5: Bedien- und Leitstandsebene{ANSI_RESET}")
    print("*" * 60)
    print(
        f"\n{ANSI_CYAN}  Voraussetzung: use_dashboard:=True use_cliff_safety:=True use_audio:=True{ANSI_RESET}"
    )
    print(f"{ANSI_CYAN}  Roboter auf ebenem Boden, kein Hindernis < 80 mm{ANSI_RESET}\n")

    rclpy.init()
    node = DashboardTestNode()

    # ROS2 Spin in separatem Thread
    spin_thread = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
    spin_thread.start()

    # Kurz warten auf Subscriber-Verbindung
    time.sleep(1.0)

    try:
        tests = asyncio.run(run_all_tests(args.ws_url, node, args.samples))
    except KeyboardInterrupt:
        node.get_logger().warn("Abgebrochen.")
        tests = []
    except Exception as e:
        node.get_logger().error(f"Fehler: {e}")
        tests = []
    finally:
        rclpy.try_shutdown()

    raise SystemExit(0 if write_results(tests, args.output) else 1)


if __name__ == "__main__":
    main()
