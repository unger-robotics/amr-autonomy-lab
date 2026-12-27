"""Erzeugt den CAN-Signalkatalog fuer die Online-Dokumentation aus der DBC.

Quelle: hardware/can-bus/amr_vehicle.dbc
Ziel:   docs/architecture/can-signalkatalog.md

Die Zieldatei wird nicht handeditiert; Aenderungen erfolgen in der
Signaldatenbank und werden mit scripts/can_generate.sh uebernommen.

Ausbaupaket K2, Phasenplan v2.1.
"""

from __future__ import annotations

import argparse

import can_model

TITLE = "CAN-Signalkatalog"
DESCRIPTION = (
    "Aus der Signaldatenbank amr_vehicle.dbc erzeugte Uebersicht aller "
    "CAN-Nachrichten, Signale, Zykluszeiten und Sendeoffsets."
)


def _signal_type(signal) -> str:
    """Kurzbezeichnung des Datentyps eines Signals."""
    if signal.is_float:
        return f"float{signal.length}"
    prefix = "" if signal.is_signed else "u"
    return f"{prefix}int{signal.length}"


def _number(value) -> str:
    """Zahlenformat ohne unnoetige Nachkommastellen."""
    if value is None:
        return "-"
    if isinstance(value, float) and value == int(value):
        return str(int(value))
    return str(value)


def _cell(text: str | None) -> str:
    """Text fuer eine Tabellenzelle; Zeilenumbrueche werden entfernt."""
    if not text:
        return "-"
    return " ".join(text.split())


def _header(db) -> list[str]:
    """Erzeuge Metadaten und Kennwerte des Katalogs."""
    lines = [
        "---",
        f"title: {TITLE}",
        f"description: {DESCRIPTION}",
        "---",
        "",
        f"# {TITLE}",
        "",
        '!!! info "Erzeugte Datei"',
        "    Diese Seite wird aus `hardware/can-bus/amr_vehicle.dbc` erzeugt",
        "    (`./scripts/can_generate.sh`). Aenderungen erfolgen ausschliesslich in der",
        "    Signaldatenbank, nicht in dieser Datei. Der Abgleich wird mit Testfall",
        "    T-09 (`tests/test_can_dbc_check.py`, Schritt 5) geprueft.",
        "",
        "Die DBC definiert Kennungen, Nutzdatenlaengen, Bitlagen, Skalierungen und",
        "Zykluszeiten. Eigene Laufzeitdefinitionen bleiben offen (SA-10). Byte-Order ist",
        "Intel (Little Endian). float32-Signale entsprechen dem `memcpy` der Firmware.",
        "",
        "| Kennwert | Wert |",
        "| --- | --- |",
        f"| Bitrate | {can_model.BITRATE_BIT_S} bit/s |",
        f"| Nachrichten | {len(db.messages)} |",
        "| Knoten | {} |".format(", ".join(node.name for node in db.nodes)),
        f"| Rechnerische Buslast | {can_model.bus_load_percent(db):.2f} Prozent (ohne Bitstopfen) |",
        "",
    ]
    return lines


def _overview(db) -> list[str]:
    """Liste die Nachrichten mit Sender, Länge und Zeitplan auf."""
    lines = [
        "## Uebersicht",
        "",
        "| Kennung | Name | Sender | Empfaenger | DLC | Zyklus [ms] | Offset [ms] | Sendeart |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for message in sorted(db.messages, key=lambda m: m.frame_id):
        attributes = {name: value.value for name, value in message.dbc.attributes.items()}
        lines.append(
            "| 0x{:03X} | {} | {} | {} | {} | {} | {} | {} |".format(
                message.frame_id,
                message.name,
                can_model.sender_of(message) or "-",
                ", ".join(can_model.receivers_of(message)) or "-",
                message.length,
                message.cycle_time if message.cycle_time else "-",
                attributes.get("GenMsgStartDelayTime", "-"),
                message.send_type or "-",
            )
        )
    lines.append("")
    return lines


def _schedule(db) -> list[str]:
    """Gruppiere den Sendeplan nach Steuergerät."""
    lines = [
        "## Sendeplan je Steuergeraet",
        "",
        "Die Offsets gelten innerhalb eines Senders; die Takte der Steuergeraete sind",
        "nicht synchronisiert. Zykluszeiten sind ganzzahlige Vielfache des Sendertakts",
        "(Fahrkern 20 ms, Sensorbasis 5 ms).",
        "",
    ]
    for node in db.nodes:
        messages = [
            m
            for m in sorted(db.messages, key=lambda m: m.frame_id)
            if can_model.sender_of(m) == node.name
        ]
        if not messages:
            continue
        tick_ms = can_model.TICK_MS.get(node.name)
        tick_label = f" (Takt {tick_ms} ms)" if tick_ms else ""
        lines.append(f"### {node.name}{tick_label}")
        lines.append("")
        lines.append("| Kennung | Name | Zyklus [ms] | Offset [ms] | Rate [Hz] |")
        lines.append("| --- | --- | --- | --- | --- |")
        for message in messages:
            attributes = {name: value.value for name, value in message.dbc.attributes.items()}
            rate = can_model.message_rate_hz(message)
            lines.append(
                "| 0x{:03X} | {} | {} | {} | {} |".format(
                    message.frame_id,
                    message.name,
                    message.cycle_time if message.cycle_time else "-",
                    attributes.get("GenMsgStartDelayTime", "-"),
                    f"{rate:.1f}" if rate else "-",
                )
            )
        lines.append("")
    return lines


def _messages(db) -> list[str]:
    """Beschreibe Bitlagen, Grenzen und Einheiten der Signale."""
    lines = ["## Nachrichten im Einzelnen", ""]
    for message in sorted(db.messages, key=lambda m: m.frame_id):
        lines.append(f"### 0x{message.frame_id:03X} {message.name}")
        lines.append("")
        if message.comment:
            lines.append(_cell(message.comment))
            lines.append("")
        lines.append("| Signal | Startbit | Laenge | Typ | Faktor | Offset | Bereich | Einheit |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
        for signal in sorted(message.signals, key=lambda s: s.start):
            lines.append(
                "| {} | {} | {} | {} | {} | {} | {} bis {} | {} |".format(
                    signal.name,
                    signal.start,
                    signal.length,
                    _signal_type(signal),
                    _number(signal.scale),
                    _number(signal.offset),
                    _number(signal.minimum),
                    _number(signal.maximum),
                    signal.unit or "-",
                )
            )
        lines.append("")
        for signal in sorted(message.signals, key=lambda s: s.start):
            if signal.choices:
                choices = ", ".join(
                    f"{key} {value}" for key, value in sorted(signal.choices.items())
                )
                lines.append(f"Wertetabelle `{signal.name}`: {choices}")
                lines.append("")
            if signal.comment:
                lines.append(f"Hinweis `{signal.name}`: {_cell(signal.comment)}")
                lines.append("")
    return lines


def _global_comment(dbc_path: str) -> list[str]:
    """Liest den globalen Kommentarblock (CM_) aus der Signaldatenbank.

    cantools haelt den datenbankweiten Kommentar nicht im Objektmodell vor,
    deshalb wird er hier aus dem Quelltext der DBC gelesen.
    """
    with open(dbc_path, encoding="utf-8") as stream:
        content = stream.read()
    start = content.find('\nCM_ "')
    if start < 0:
        return []
    start += len('\nCM_ "')
    end = content.find('";', start)
    if end < 0:
        return []
    return content[start:end].splitlines()


def _traceability(dbc_path: str) -> list[str]:
    """Übernimm den Kommentar zur Herkunft der Daten."""
    lines = ["## Herkunft der Festlegungen", ""]
    comment = _global_comment(dbc_path)
    if not comment:
        return []
    lines.append("Wortlaut des datenbankweiten Kommentars in `amr_vehicle.dbc`:")
    lines.append("")
    lines.append("```text")
    lines.extend(comment)
    lines.append("```")
    lines.append("")
    return lines


def erzeuge(dbc_pfad: str | None = None) -> str:
    """Erzeugt den Signalkatalog als Markdown-Text."""
    db = can_model.load_database(dbc_pfad)
    lines: list[str] = []
    lines.extend(_header(db))
    lines.extend(_overview(db))
    lines.extend(_schedule(db))
    lines.extend(_messages(db))
    lines.extend(_traceability(dbc_pfad or can_model.DBC_PATH))
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    """Schreibe den erzeugten Katalog in die angegebene Datei."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dbc", default=can_model.DBC_PATH, help="Pfad der Signaldatenbank")
    parser.add_argument("--output", required=True, help="Pfad der zu schreibenden Markdown-Datei")
    args = parser.parse_args()
    with open(args.output, "w", encoding="utf-8") as stream:
        stream.write(erzeuge(args.dbc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
