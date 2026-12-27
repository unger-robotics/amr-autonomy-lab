"""Erzeuge die CAN-Empfangsdaten für IT-08 und T-10 ohne cantools auf dem Pi."""

import can_model


def main() -> None:
    """Gib das reproduzierbare Python-Modul für die Bestandsnachrichten aus."""
    database = can_model.load_database()
    print('"""CAN-Bestand aus amr_vehicle.dbc, erzeugt mit scripts/can_generate.sh."""\n')
    print("from typing import NamedTuple\n\n")
    print("class FrameSpec(NamedTuple):")
    print('    """Beschreibe Länge, Zyklus, Startversatz und mögliche Sofortmeldung."""\n')
    print(
        "    node: str\n    dlc: int\n    period_ms: int\n    offset_ms: int\n    can_trigger: bool\n\n"
    )
    print("PERIODIC = {")
    for frame_id in can_model.LEGACY_FRAME_IDS:
        message = database.get_message_by_frame_id(frame_id)
        if not message.cycle_time:
            continue
        if message.dbc is None or message.send_type not in {"cyclic", "cyclicAndEvent"}:
            raise ValueError(f"Sendeart fehlt für {frame_id:#05x}")
        offset_ms = message.dbc.attributes["GenMsgStartDelayTime"].value
        node = can_model.sender_of(message).removesuffix("_ECU").lower()
        can_trigger = message.send_type == "cyclicAndEvent"
        print(
            f'    0x{frame_id:03X}: FrameSpec("{node}", {message.length}, '
            f"{message.cycle_time}, {offset_ms}, {can_trigger}),"
        )
    print("}")
    imu = database.get_message_by_frame_id(0x130)
    for signal in imu.signals:
        print(f"{signal.name.upper()}_SCALE = {signal.scale}")


if __name__ == "__main__":
    main()
