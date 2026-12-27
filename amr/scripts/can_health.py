"""Beobachte CAN-Empfang und getrennte Heartbeats für SA-15 und SIA-18."""

from typing import TYPE_CHECKING

if TYPE_CHECKING or not __package__:
    from can_layout import PERIODIC
else:
    from .can_layout import PERIODIC

ERROR_FLAG = 0x20000000
BUS_OFF = 0x40
RESTARTED = 0x100
HEARTBEATS = {"sensor": 0x1F0, "drive": 0x2F0}
# Arbeitsregel für die Diagnose, keine Eingriffs- oder Freigabeschwelle.
MISSED_CYCLES = 3
PUBLISH_PERIOD_S = 0.5


class CanHealth:
    """Trenne letzte gültige Datenframes von SocketCAN-Fehlern und Empfangslücken."""

    def __init__(self, started_at_ns: int) -> None:
        """Starte die Wartezeit für beide Steuergeräte auf derselben monotonen Uhr."""
        self.started_at_ns = started_at_ns
        self.last_seen_ns: dict[int, int] = {}
        self.error_frames = 0
        self.last_error_mask = 0
        self.bus_state = "NO_ERROR_OBSERVED"
        self.last_error_ns: int | None = None

    def observe(self, frame_id: int, dlc: int, received_at_ns: int) -> bool:
        """Erfasse einen Eingang vor der Sensordekodierung.

        Args:
            frame_id: SocketCAN-Kennung einschließlich Flags.
            dlc: Nutzdatenlänge in Byte.
            received_at_ns: Monotone Zeit beim Lesen des Sockets.

        Returns:
            True nur für ein gültiges Datenframe des periodischen Profils.
        """
        if frame_id & ERROR_FLAG:
            self.error_frames += 1
            self.last_error_mask = frame_id & (ERROR_FLAG - 1)
            self.last_error_ns = received_at_ns
            if frame_id & BUS_OFF:
                self.bus_state = "BUS_OFF"
            elif frame_id & RESTARTED:
                self.bus_state = "RESTARTED"
            elif self.bus_state != "BUS_OFF":
                self.bus_state = "ERROR_OBSERVED"
            return False
        # Erweiterte Kennungen und RTR haben kein Gegenstück im DBC-Profil.
        spec = PERIODIC.get(frame_id)
        if spec is None or dlc != spec.dlc:
            return False
        self.last_seen_ns[frame_id] = received_at_ns
        return True

    def snapshot(self, now_ns: int) -> dict:
        """Melde Alter in ms, den letzten beobachteten Fehler und beide ECU-Zustände."""
        states = {}
        for node, frame_id in HEARTBEATS.items():
            previous_ns = self.last_seen_ns.get(frame_id, self.started_at_ns)
            timeout_ns = MISSED_CYCLES * PERIODIC[frame_id].period_ms * 1_000_000
            if now_ns - previous_ns >= timeout_ns:
                states[node] = "ECU_LOST"
            else:
                states[node] = "OK" if frame_id in self.last_seen_ns else "WAITING"
        return {
            "frame_age_ms": {
                f"0x{frame_id:03X}": (now_ns - self.last_seen_ns[frame_id]) / 1e6
                if frame_id in self.last_seen_ns
                else None
                for frame_id in PERIODIC
            },
            "heartbeat": states,
            "provisional_missed_cycles": MISSED_CYCLES,
            "bus_state": self.bus_state,
            "error_frames": self.error_frames,
            "last_error_mask": self.last_error_mask,
            "last_error_age_ms": None
            if self.last_error_ns is None
            else (now_ns - self.last_error_ns) / 1e6,
        }
