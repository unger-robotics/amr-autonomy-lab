#!/usr/bin/env python3
"""
Gesamt-Validierungsbericht-Generator fuer den AMR-Roboter.

Liest JSON-Ergebnisdateien aus dem scripts/-Verzeichnis und generiert
einen Markdown-Report mit Pass/Fail-Bewertung aller Testbereiche.

Standalone-Skript ohne ROS2-Abhaengigkeit (nur json, datetime, sys, pathlib).

Verwendung:
    python3 validation_report.py
    python3 validation_report.py /pfad/zu/ergebnissen/

Ergebnis: validation_report_YYYYMMDD.md im gewählten Ergebnisverzeichnis.
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

# ===========================================================================
# Konfiguration: Erwartete Ergebnis-Dateien
# ===========================================================================

ERGEBNIS_DATEIEN = {
    "encoder": "encoder_results.json",
    "motor": "motor_results.json",
    "umbmark": "umbmark_results.json",
    "pid": "pid_results.json",
    "kinematic": "kinematic_results.json",
    "slam": "slam_results.json",
    "nav": "nav_results.json",
    "nav_square": "nav_square_results.json",
    "docking": "docking_results.json",
    "rplidar": "rplidar_results.json",
    "sensor": "sensor_results.json",
    "dashboard": "dashboard_results.json",
}

# ===========================================================================
# Akzeptanzkriterien (Anforderung -> Prueffunktion)
# ===========================================================================

KRITERIEN: list[dict[str, Any]] = [
    # --- Encoder ---
    {
        "bereich": "Encoder",
        "kriterium": "Ticks/Rev",
        "anforderung": "740-760",
        "datei": "encoder",
        "pfad": None,  # Aggregation ueber pruef_fn
        "pruef_fn": lambda daten: _encoder_ticks_check(daten),
    },
    # --- Motor ---
    {
        "bereich": "Motor",
        "kriterium": "Deadzone (PWM)",
        "anforderung": "30-40",
        "datei": "motor",
        "pfad": "config.pwm_deadzone",
        "pruef": lambda v: 30 <= v <= 40 if v is not None else None,
    },
    {
        "bereich": "Safety",
        "kriterium": "Failsafe",
        "anforderung": "400-600 ms",
        "datei": "motor",
        "pfad": "failsafe.timeout_measured_ms",
        "pruef": lambda v: 400 <= v <= 600 if v is not None else None,
    },
    {
        "bereich": "Safety",
        "kriterium": "Failsafe ausgeloest",
        "anforderung": "true",
        "datei": "motor",
        "pfad": "failsafe.failsafe_triggered",
        "pruef": lambda v: v is True if v is not None else None,
    },
    # --- PID ---
    {
        "bereich": "PID",
        "kriterium": "Anstiegszeit",
        "anforderung": "< 5000 ms",
        "datei": "pid",
        "pfad": "rise_time_ms",
        "pruef": lambda v: v < 5000 if v is not None else None,
    },
    {
        "bereich": "PID",
        "kriterium": "Ueberschwingen",
        "anforderung": "< 15%",
        "datei": "pid",
        "pfad": "overshoot_pct",
        "pruef": lambda v: v < 15.0 if v is not None else None,
    },
    # --- Kinematik ---
    {
        "bereich": "Kinematik",
        "kriterium": "Geradeaus-Fehler",
        "anforderung": "< 5%",
        "datei": "kinematic",
        "pfad": None,
        "pruef_fn": lambda daten: _kinematic_gerade_check(daten),
    },
    {
        "bereich": "Kinematik",
        "kriterium": "Laterale Drift",
        "anforderung": "< 50 mm",
        "datei": "kinematic",
        "pfad": None,
        "pruef_fn": lambda daten: _kinematic_drift_check(daten),
    },
    {
        "bereich": "Kinematik",
        "kriterium": "Drehwinkel-Fehler",
        "anforderung": "< 5 deg",
        "datei": "kinematic",
        "pfad": None,
        "pruef_fn": lambda daten: _kinematic_drehung_check(daten),
    },
    # --- UMBmark ---
    {
        "bereich": "UMBmark",
        "kriterium": "E_max_syst",
        "anforderung": "< 50 mm",
        "datei": "umbmark",
        "pfad": "ergebnisse.E_max_syst_mm",
        "pruef": lambda v: v < 50.0 if v is not None else None,
    },
    # --- SLAM ---
    {
        "bereich": "SLAM",
        "kriterium": "ATE",
        "anforderung": "< 0.20 m",
        "datei": "slam",
        "pfad": "ate_m",
        "pruef": lambda v: v < 0.20 if v is not None else None,
    },
    {
        "bereich": "SLAM",
        "kriterium": "TF-Rate map->odom",
        "anforderung": ">= 1.5 Hz",
        "datei": "slam",
        "pfad": "tf_rate_map_odom_hz",
        "pruef": lambda v: v >= 1.5 if v is not None else None,
    },
    {
        "bereich": "SLAM",
        "kriterium": "TF-Rate odom->base_link",
        "anforderung": ">= 15 Hz",
        "datei": "slam",
        "pfad": "tf_rate_odom_base_hz",
        "pruef": lambda v: v >= 15.0 if v is not None else None,
    },
    {
        "bereich": "SLAM",
        "kriterium": "Topic-Rate /odom",
        "anforderung": ">= 15 Hz",
        "datei": "slam",
        "pfad": "topic_rate_odom_hz",
        "pruef": lambda v: v >= 15.0 if v is not None else None,
    },
    {
        "bereich": "SLAM",
        "kriterium": "Topic-Rate /scan",
        "anforderung": ">= 5 Hz",
        "datei": "slam",
        "pfad": "topic_rate_scan_hz",
        "pruef": lambda v: v >= 5.0 if v is not None else None,
    },
    {
        "bereich": "SLAM",
        "kriterium": "Topic-Rate /imu",
        "anforderung": ">= 25 Hz",
        "datei": "slam",
        "pfad": "topic_rate_imu_hz",
        "pruef": lambda v: v >= 25.0 if v is not None else None,
    },
    # Keine zweite Bewertung mit veralteten Grenzwerten im Sammelbericht.
    {
        "bereich": "Navigation",
        "kriterium": "IT-05 Nav2 (map)",
        "anforderung": "4 Ziele, je ≤ 0,03 m und ≤ 0,05 rad, Nav2 erfolgreich",
        "datei": "nav",
        "pruef_fn": lambda data: _program_result(data, "nav2"),
    },
    {
        "bereich": "Navigation",
        "kriterium": "IT-06 Vektorfahrt (odom)",
        "anforderung": "4 Ziele, je ≤ 0,03 m und ≤ 0,05 rad",
        "datei": "nav_square",
        "pruef_fn": lambda data: _program_result(data, "nav_square_cmd_vel"),
    },
    {
        "bereich": "Docking",
        "kriterium": "IT-07 Quote und größter Versatzbetrag",
        "anforderung": "≥ 80 %, jeder Erfolg < 2 cm",
        "datei": "docking",
        "pruef_fn": lambda data: _program_result(data, "docking"),
    },
    # --- RPLIDAR ---
    {
        "bereich": "RPLIDAR",
        "kriterium": "Scan-Rate",
        "anforderung": ">= 5 Hz (5 min)",
        "datei": "rplidar",
        "pfad": "scan_rate_stability.mean_rate_hz",
        "pruef": lambda v: v >= 5.0 if v is not None else None,
    },
    {
        "bereich": "RPLIDAR",
        "kriterium": "Datenqualitaet",
        "anforderung": "Noise < 30 mm",
        "datei": "rplidar",
        "pfad": "data_quality.noise_stddev_m",
        "pruef": lambda v: v < 0.03 if v is not None else None,
    },
    {
        "bereich": "RPLIDAR",
        "kriterium": "Static TF",
        "anforderung": "Yaw-Fehler < 3 deg",
        "datei": "rplidar",
        "pfad": "static_tf.yaw_error_deg",
        "pruef": lambda v: v < 3.0 if v is not None else None,
    },
    # --- Sensor (Ultraschall + Cliff) ---
    {
        "bereich": "Sensor",
        "kriterium": "US Rate",
        "anforderung": ">= 7 Hz",
        "datei": "sensor",
        "pfad": "us_connectivity.rate_hz",
        "pruef": lambda v: v >= 7.0 if v is not None else None,
    },
    {
        "bereich": "Sensor",
        "kriterium": "US Genauigkeit",
        "anforderung": "< 5%",
        "datei": "sensor",
        "pfad": "us_static.fehler_pct",
        "pruef": lambda v: v < 5.0 if v is not None else None,
    },
    {
        "bereich": "Sensor",
        "kriterium": "US Wiederholgenauigkeit",
        "anforderung": "Std < 15 mm",
        "datei": "sensor",
        "pfad": "us_repeatability.std_m",
        "pruef": lambda v: v < 0.015 if v is not None else None,
    },
    {
        "bereich": "Sensor",
        "kriterium": "Cliff Rate",
        "anforderung": ">= 15 Hz",
        "datei": "sensor",
        "pfad": "cliff_connectivity.rate_hz",
        "pruef": lambda v: v >= 15.0 if v is not None else None,
    },
    {
        "bereich": "Sensor",
        "kriterium": "Cliff Boden",
        "anforderung": "0 Fehlalarme",
        "datei": "sensor",
        "pfad": "cliff_ground.cliff_false_alarms",
        "pruef": lambda v: v == 0 if v is not None else None,
    },
    # --- Dashboard ---
    {
        "bereich": "Dashboard",
        "kriterium": "IT-09 Gesamturteil mit maximaler cmd_vel-Latenz",
        "anforderung": "5 Teiltests, vollständige Zuordnung, Maximum < 300 ms",
        "datei": "dashboard",
        "pruef_fn": lambda data: _program_result(data, "dashboard_phase5"),
    },
    {
        "bereich": "Dashboard",
        "kriterium": "Telemetrie-Vollstaendigkeit",
        "anforderung": "5/5 Pflicht-Typen",
        "datei": "dashboard",
        "pfad": None,
        "pruef_fn": lambda daten: _dashboard_telemetrie_check(daten),
    },
    {
        "bereich": "Dashboard",
        "kriterium": "Deadman-Timer",
        "anforderung": "< 500 ms",
        "datei": "dashboard",
        "pfad": None,
        "pruef_fn": lambda daten: _dashboard_deadman_check(daten),
    },
    {
        "bereich": "Dashboard",
        "kriterium": "Audio-Feedback",
        "anforderung": "4/4 Keys",
        "datei": "dashboard",
        "pfad": None,
        "pruef_fn": lambda daten: _dashboard_audio_check(daten),
    },
    {
        "bereich": "Dashboard",
        "kriterium": "Notaus (Stopp-Latenz)",
        "anforderung": "< 100 ms",
        "datei": "dashboard",
        "pfad": None,
        "pruef_fn": lambda daten: _dashboard_notaus_check(daten),
    },
]

# Projektfragen-Zuordnung
PF_ZUORDNUNG = {
    "PF1": {
        "titel": "Echtzeit (PID + Safety)",
        "bereiche": ["PID", "Safety", "Sensor"],
    },
    "PF2": {
        "titel": "Praezision (Encoder + Kinematik + UMBmark + SLAM + Navigation)",
        "bereiche": ["Encoder", "Kinematik", "UMBmark", "SLAM", "Navigation", "RPLIDAR"],
    },
    "PF3": {
        "titel": "Docking (ArUco-Marker)",
        "bereiche": ["Docking"],
    },
}


# ===========================================================================
# Aggregations-Hilfsfunktionen fuer pruef_fn
# ===========================================================================


def _encoder_ticks_check(daten):
    """Mittelwert aus recommended_ticks_per_rev_left/right, pruefe 740-760."""
    if not isinstance(daten, dict):
        return (None, None)
    left = daten.get("recommended_ticks_per_rev_left")
    right = daten.get("recommended_ticks_per_rev_right")
    if left is None or right is None:
        return (None, None)
    mittel = (left + right) / 2.0
    passed = 740 <= mittel <= 760
    return (round(mittel, 1), passed)


def _kinematic_gerade_check(daten):
    """Strecken-Fehler aus Geradeausfahrt-Test, pruefe < 5%."""
    erg = _finde_kinematic_test(daten, "Geradeausfahrt")
    if erg is None:
        return (None, None)
    val = erg.get("strecke_fehler_pct")
    if val is None:
        return (None, None)
    return (round(val, 2), val < 5.0)


def _kinematic_drift_check(daten):
    """Laterale Drift aus Geradeausfahrt-Test, pruefe < 50 mm."""
    erg = _finde_kinematic_test(daten, "Geradeausfahrt")
    if erg is None:
        return (None, None)
    val = erg.get("laterale_drift_m")
    if val is None:
        return (None, None)
    val_mm = val * 1000.0
    return (f"{val_mm:.1f} mm", val_mm < 50.0)


def _kinematic_drehung_check(daten):
    """Max. Winkelfehler aus 90-Grad-Drehung, pruefe < 5 deg."""
    erg = _finde_kinematic_test(daten, "90-Grad-Drehung")
    if erg is None:
        return (None, None)
    val = erg.get("max_fehler_deg")
    if val is None:
        return (None, None)
    return (round(val, 2), val < 5.0)


def _finde_kinematic_test(daten, testname):
    """Findet einen Test in der Kinematik-Ergebnis-Liste (Array)."""
    if not isinstance(daten, list):
        return None
    for eintrag in daten:
        if isinstance(eintrag, dict) and eintrag.get("test") == testname:
            return eintrag
    return None


def _program_result(report: dict, program: str) -> tuple[str, bool | None]:
    """Übernimm ausschließlich das vollständige Urteil des zuständigen Prüfprogramms.

    Args:
        report: Geladener Ergebnisdatensatz. Altbestände haben keinen Vollständigkeitsbeleg.
        program: Erwartete Kennung, damit die beiden Fahrverfahren getrennt bleiben.

    Returns:
        Messwert und Urteil. Ohne konsistenten Nachweis bleibt das Kriterium ausstehend.
    """
    incomplete = ("UNVOLLSTÄNDIG", None)
    if not isinstance(report, dict) or report.get("complete") is not True:
        return incomplete
    if report.get("test", report.get("test_name")) != program:
        return incomplete
    passed = report.get("all_passed")
    if not isinstance(passed, bool) or report.get("result") != ("PASS" if passed else "FAIL"):
        return incomplete

    if program == "docking":
        stats = report.get("statistik")
        trials = report.get("versuche")
        if (
            not isinstance(stats, dict)
            or not isinstance(trials, list)
            or not trials
            or len(trials) != report.get("planned_trials")
            or stats.get("erfolge") is None
            or stats.get("valid_offsets") != stats["erfolge"]
        ):
            return incomplete
        peak_cm = stats.get("max_abs_offset_cm")
        if peak_cm is None and stats["erfolge"] != 0:
            return incomplete
        offset = f"{peak_cm} cm" if peak_cm is not None else "kein Erfolg"
        return f"{stats['erfolge']}/{len(trials)}, {offset}", passed

    if program == "dashboard_phase5":
        latency = _dashboard_find_test(report, "cmd_vel_latenz")
        if not latency or latency.get("complete") is not True:
            return incomplete
        metrics = latency.get("metrics")
        if not isinstance(metrics, dict) or len(report["tests"]) != 5:
            return incomplete
        measurements = metrics.get("measurements")
        if (
            not isinstance(measurements, list)
            or not measurements
            or metrics.get("max_ms") is None
            or len(measurements) != metrics.get("samples")
            or len(measurements) != metrics.get("expected")
        ):
            return incomplete
        return f"{metrics['samples']}/{metrics['expected']}, {metrics['max_ms']} ms", passed

    rows = report.get("waypoints")
    if (
        not isinstance(rows, list)
        or len(rows) != 4
        or not all(
            isinstance(row, dict)
            and row.get("xy_error") is not None
            and row.get("yaw_error") is not None
            and row.get("waypoint")
            for row in rows
        )
    ):
        return incomplete
    count = sum(row.get("passed") is True for row in rows)
    return (f"{count}/4 Ziele", passed) if passed == (count == 4) else incomplete


def _dashboard_find_test(daten, test_name):
    """Findet einen Test in dashboard_results.json per name."""
    if not isinstance(daten, dict):
        return None
    tests = daten.get("tests")
    if not isinstance(tests, list):
        return None
    for t in tests:
        if isinstance(t, dict) and t.get("name") == test_name:
            return t
    return None


def _dashboard_telemetrie_check(daten):
    """Telemetrie-Vollstaendigkeit, pruefe empfangen >= erwartet."""
    t = _dashboard_find_test(daten, "telemetrie_vollstaendigkeit")
    if t is None:
        return (None, None)
    m = t.get("metrics", {})
    empfangen = m.get("empfangen")
    erwartet = m.get("erwartet")
    if empfangen is None or erwartet is None:
        return (None, None)
    return (f"{empfangen}/{erwartet}", empfangen >= erwartet)


def _dashboard_deadman_check(daten):
    """Deadman-Timer, pruefe stopp_ms < 500."""
    t = _dashboard_find_test(daten, "deadman_timer")
    if t is None:
        return (None, None)
    m = t.get("metrics", {})
    val = m.get("stopp_ms")
    if val is None:
        return (None, None)
    return (f"{val} ms", val < 500.0)


def _dashboard_audio_check(daten):
    """Audio-Feedback, pruefe empfangen >= 4."""
    t = _dashboard_find_test(daten, "audio_feedback")
    if t is None:
        return (None, None)
    m = t.get("metrics", {})
    val = m.get("empfangen")
    if val is None:
        return (None, None)
    return (f"{val}/4", val >= 4)


def _dashboard_notaus_check(daten):
    """Notaus-Stopp-Latenz, pruefe stopp_ms < 100."""
    t = _dashboard_find_test(daten, "notaus")
    if t is None:
        return (None, None)
    m = t.get("metrics", {})
    val = m.get("stopp_ms")
    if val is None:
        return (None, None)
    return (f"{val} ms", val < 100.0)


# ===========================================================================
# Hilfsfunktionen
# ===========================================================================


def lade_json(pfad):
    """Laedt eine JSON-Datei. Gibt None zurueck wenn nicht vorhanden."""
    if not pfad.exists():
        return None
    try:
        with open(pfad) as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def wert_aus_pfad(daten, pfad_str):
    """Extrahiert einen Wert aus verschachteltem Dict ueber Punkt-Pfad.

    Beispiel: wert_aus_pfad(d, 'statistik.erfolgsquote_pct')
    entspricht d['statistik']['erfolgsquote_pct']
    """
    if daten is None:
        return None
    teile = pfad_str.split(".")
    aktuell = daten
    for teil in teile:
        if isinstance(aktuell, dict) and teil in aktuell:
            aktuell = aktuell[teil]
        else:
            return None
    return aktuell


def bewerte_kriterium(kriterium, alle_daten):
    """Bewertet ein einzelnes Kriterium gegen die geladenen Daten.

    Unterstuetzt zwei Modi:
    - 'pruef' + 'pfad': Einfacher Wert-Lookup ueber Punkt-Pfad, dann Lambda
    - 'pruef_fn': Aggregationsfunktion, erhaelt das gesamte Daten-Dict,
      gibt (wert, passed) zurueck

    Rueckgabe: (wert_str, status_str)
        wert_str:   Formatierter Messwert oder 'AUSSTEHEND'
        status_str: 'PASS', 'FAIL', oder 'AUSSTEHEND'
    """
    datei_key = kriterium["datei"]
    daten = alle_daten.get(datei_key)

    if daten is None:
        return ("AUSSTEHEND", "AUSSTEHEND")

    # Modus 1: pruef_fn (Aggregation ueber gesamtes Dict/Liste)
    if "pruef_fn" in kriterium:
        wert, passed = kriterium["pruef_fn"](daten)
        if wert is None:
            return ("N/A", "AUSSTEHEND")
        if passed is None:
            return (str(wert), "AUSSTEHEND")
        return (str(wert), "PASS" if passed else "FAIL")

    # Modus 2: Einfacher pfad + pruef Lambda
    pfad = kriterium.get("pfad")
    if pfad is None:
        return ("N/A", "AUSSTEHEND")

    wert = wert_aus_pfad(daten, pfad)

    if wert is None:
        return ("N/A", "AUSSTEHEND")

    # Prueffunktion anwenden
    ergebnis = kriterium["pruef"](wert)

    if ergebnis is None:
        return (str(wert), "AUSSTEHEND")

    wert_str = str(wert)
    status_str = "PASS" if ergebnis else "FAIL"
    return (wert_str, status_str)


# ===========================================================================
# Report-Generierung
# ===========================================================================


def generiere_report(ergebnis_verzeichnis):
    """Liefere den Markdown-Text für bisherige Aufrufer."""
    return build_report(ergebnis_verzeichnis)[0]


def build_report(result_dir: Path) -> tuple[str, bool]:
    """Erzeuge Text und Prozessurteil gemeinsam aus den vorhandenen Prüfdateien.

    Args:
        result_dir: Verzeichnis der JSON-Dateien einer Messreihe.

    Returns:
        Markdown und die Aussage, ob sämtliche Kriterien belegt und bestanden sind.
    """
    # Alle JSON-Dateien laden
    alle_daten = {}
    for key, dateiname in ERGEBNIS_DATEIEN.items():
        pfad = result_dir / dateiname
        alle_daten[key] = lade_json(pfad)

    # Zeitstempel
    jetzt = datetime.now()
    ts = jetzt.strftime("%Y-%m-%d %H:%M")

    # Kriterien bewerten
    bewertungen = []
    for k in KRITERIEN:
        wert_str, status_str = bewerte_kriterium(k, alle_daten)
        bewertungen.append(
            {
                "bereich": k["bereich"],
                "kriterium": k["kriterium"],
                "anforderung": k["anforderung"],
                "wert": wert_str,
                "status": status_str,
            }
        )

    # Zaehlung
    gesamt = len(bewertungen)
    bestanden = sum(1 for b in bewertungen if b["status"] == "PASS")
    fehlgeschlagen = sum(1 for b in bewertungen if b["status"] == "FAIL")
    ausstehend = sum(1 for b in bewertungen if b["status"] == "AUSSTEHEND")

    # Geladene / fehlende Dateien
    geladene = [k for k, v in alle_daten.items() if v is not None]
    fehlende = [k for k, v in alle_daten.items() if v is None]

    # Report zusammenbauen
    zeilen = []
    zeilen.append("# AMR Validierungsbericht")
    zeilen.append("")
    zeilen.append(f"**Datum:** {ts}")
    zeilen.append("**Hardware:** XIAO ESP32-S3 + RPi5 + Cytron MDD3A")
    zeilen.append("**Roboter:** AMR Differentialantrieb, 65 mm Raeder, 178 mm Spurbreite")
    zeilen.append("")

    # Zusammenfassung
    zeilen.append("## Zusammenfassung")
    zeilen.append("")
    zeilen.append(f"Bestanden: {bestanden}/{gesamt} Kriterien")
    if fehlgeschlagen > 0:
        zeilen.append(f"Fehlgeschlagen: {fehlgeschlagen}")
    if ausstehend > 0:
        zeilen.append(f"Ausstehend: {ausstehend}")
    zeilen.append("")

    # Datenstatus
    zeilen.append("### Datenquellen")
    zeilen.append("")
    if geladene:
        zeilen.append(f"Geladen: {', '.join(geladene)}")
    if fehlende:
        zeilen.append(f"Fehlend: {', '.join(fehlende)}")
    zeilen.append("")

    # Detailergebnisse
    zeilen.append("## Detailergebnisse")
    zeilen.append("")
    zeilen.append("| Testbereich | Kriterium | Anforderung | Ergebnis | Status |")
    zeilen.append("|-------------|-----------|-------------|----------|--------|")

    for b in bewertungen:
        zeilen.append(
            f"| {b['bereich']} | {b['kriterium']} | {b['anforderung']} "
            f"| {b['wert']} | {b['status']} |"
        )

    zeilen.append("")

    # Projektfragen-Zuordnung
    zeilen.append("## Projektfragen-Zuordnung")
    zeilen.append("")

    for pf_key, pf_info in PF_ZUORDNUNG.items():
        relevante = [b for b in bewertungen if b["bereich"] in pf_info["bereiche"]]

        if not relevante:
            pf_status = "AUSSTEHEND"
        elif all(b["status"] == "PASS" for b in relevante):
            pf_status = "PASS"
        elif any(b["status"] == "FAIL" for b in relevante):
            pf_status = "FAIL"
        else:
            pf_status = "AUSSTEHEND"

        bereiche_str = ", ".join(
            f"{b['bereich']}/{b['kriterium']}={b['status']}" for b in relevante
        )
        zeilen.append(f"- **{pf_key} ({pf_info['titel']}):** {pf_status}")
        zeilen.append(f"  - Kriterien: {bereiche_str}")

    zeilen.append("")

    # Gesamtbewertung
    all_passed = gesamt > 0 and fehlgeschlagen == 0 and ausstehend == 0
    if all_passed:
        zeilen.append("## Gesamtbewertung: BESTANDEN")
    elif fehlgeschlagen > 0:
        zeilen.append("## Gesamtbewertung: NICHT BESTANDEN")
    else:
        zeilen.append("## Gesamtbewertung: UNVOLLSTAENDIG")
    zeilen.append("")

    return "\n".join(zeilen), all_passed


# ===========================================================================
# Hauptprogramm
# ===========================================================================


def main() -> None:
    """Schreibe den Bericht neben die Messdaten und melde offene Kriterien per Rückgabecode."""
    result_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    if not result_dir.is_dir():
        raise SystemExit(f'Ergebnisverzeichnis "{result_dir}" fehlt.')

    print(f"Ergebnisverzeichnis {result_dir}")
    for filename in ERGEBNIS_DATEIEN.values():
        status = "gefunden" if (result_dir / filename).exists() else "FEHLT"
        print(f"  {filename:30s} {status}")

    report, passed = build_report(result_dir)
    print(report)
    # Der Skriptordner ist im Container nur lesbar eingebunden.
    output_path = result_dir / f"validation_report_{datetime.now():%Y%m%d}.md"
    output_path.write_text(report, encoding="utf-8")
    print(f"Bericht gespeichert in {output_path}")
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
