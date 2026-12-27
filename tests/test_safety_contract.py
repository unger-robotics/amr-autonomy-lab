"""Prüfe die AP03-Sollregeln mit synthetischen Eingaben und historischen Messdaten.

Das Modell ist ausschließlich ein Prüforakel für L1 § 13. Es sendet keine Befehle
und ersetzt weder die ausstehende K5-Implementierung noch eine Messung am Fahrzeug.
"""

import json
import math
from dataclasses import dataclass
from enum import StrEnum
from operator import le, lt
from pathlib import Path

import pytest


class Mode(StrEnum):
    """Benenne die Betriebsarten aus SIA-11."""

    SERIAL_REFERENCE = "SERIAL_REFERENCE"
    CAN_SHADOW = "CAN_SHADOW"
    CAN_PRIMARY = "CAN_PRIMARY"
    SERVICE = "SERVICE"
    FAILSAFE = "FAILSAFE"


REFERENCE, SHADOW, PRIMARY, SERVICE, FAILSAFE = Mode
DRIVING = {REFERENCE, SHADOW, PRIMARY}
NEIGHBORS = {
    REFERENCE: {SHADOW, SERVICE},
    SHADOW: {REFERENCE, PRIMARY},
    PRIMARY: {SHADOW},
    SERVICE: {REFERENCE},
    FAILSAFE: DRIVING,
}


@dataclass
class ModeModel:
    """Prüfe einen bestätigten Modus mit explizitem Wiederanlauf nach SIA-11."""

    mode: Mode

    def request(
        self, target: Mode, *, confirmed: bool, stationary: bool, fault_present: bool
    ) -> bool:
        """Übernimm nur einen zulässigen und bestätigten Wechsel.

        Args:
            target: Angeforderter Zielmodus.
            confirmed: Bestätigung für genau diese Anforderung.
            stationary: Beide Räder stehen.
            fault_present: Eine Sperrursache besteht weiterhin.

        Returns:
            Wahr bei einem übernommenen Wechsel.
        """
        if not confirmed or fault_present or target not in NEIGHBORS[self.mode]:
            return False
        if SERVICE in (self.mode, target) and not stationary:
            return False
        self.mode = target
        return True

    def source(
        self,
        serial_age_ms: int | None,
        can_age_ms: int | None,
        *,
        cliff_age_ms: int | None = 0,
        emergency_stop: bool = False,
    ) -> str | None:
        """Bestimme die wirksame Quelle, ohne die zweite Quelle als Ersatz zu verwenden.

        Args:
            serial_age_ms: Alter des gültigen seriellen Befehls, None vor der ersten Nachricht.
            can_age_ms: Alter des CAN-Befehls, None vor der ersten Nachricht.
            cliff_age_ms: Alter der letzten Freimeldung, None vor dem ersten Kantenframe.
            emergency_stop: Aktiver Notstopp.

        Returns:
            Name der freigegebenen Quelle oder None bei gesperrtem Antrieb.
        """
        if self.mode not in DRIVING:
            return None
        if emergency_stop or (cliff_age_ms is not None and cliff_age_ms >= 200):
            self.mode = FAILSAFE
            return None
        if self.mode == PRIMARY:
            if cliff_age_ms is None:
                return None
            name, age_ms, timeout_ms = "can", can_age_ms, 300
        else:
            name, age_ms, timeout_ms = "serial", serial_age_ms, 500
        if age_ms is None:
            return None
        if age_ms >= timeout_ms:
            self.mode = FAILSAFE
            return None
        return name


@pytest.mark.parametrize(
    ("mode", "serial_only", "can_only", "both"),
    [
        (REFERENCE, "serial", None, "serial"),
        (SHADOW, "serial", None, "serial"),
        (PRIMARY, None, "can", "can"),
        (SERVICE, None, None, None),
        (FAILSAFE, None, None, None),
    ],
)
def test_only_selected_source_can_drive(
    mode: Mode, serial_only: str | None, can_only: str | None, both: str | None
) -> None:
    """Prüfe in jedem Modus fehlende, fremde und gleichzeitige Eingänge (SIA-11).

    Args:
        mode: Aktuell bestätigter Modus.
        serial_only: Erwartete Quelle bei ausschließlich seriellem Eingang.
        can_only: Erwartete Quelle bei ausschließlich CAN-Eingang.
        both: Erwartete Quelle bei zwei frischen Eingängen.
    """
    model = ModeModel(mode)
    assert model.source(None, None) is None
    assert model.source(0, None) == serial_only
    assert model.source(None, 0) == can_only
    assert model.source(0, 0) == both
    assert model.mode == mode


@pytest.mark.parametrize("mode", [REFERENCE, SHADOW, PRIMARY])
def test_timeout_latches_despite_fresh_foreign_source(mode: Mode) -> None:
    """Prüfe SIA-04/11/12/13 mit frischer Gegenquelle und expliziter Rückkehr.

    Args:
        mode: Zu prüfender Fahrmodus.
    """
    model = ModeModel(mode)
    assert model.source(0, 0, cliff_age_ms=None) == (None if mode == PRIMARY else "serial")
    assert model.source(499, 299, cliff_age_ms=199) is not None
    serial_age_ms, can_age_ms = (0, 300) if mode == PRIMARY else (500, 0)
    assert model.source(serial_age_ms, can_age_ms) is None
    for attempt in ("timeout", "cliff", "emergency"):
        if attempt == "cliff":
            assert model.source(0, 0, cliff_age_ms=200) is None
        if attempt == "emergency":
            assert model.source(0, 0, emergency_stop=True) is None
        assert model.mode == FAILSAFE
        assert model.source(0, 0) is None
        assert not model.request(mode, confirmed=True, stationary=True, fault_present=True)
        assert not model.request(mode, confirmed=False, stationary=True, fault_present=False)
        assert model.mode == FAILSAFE
        assert model.request(mode, confirmed=True, stationary=True, fault_present=False)
        assert model.source(None, None) is None
        assert model.source(0, 0) is not None


@pytest.mark.parametrize("mode", list(Mode))
def test_requests_follow_transition_graph(mode: Mode) -> None:
    """Prüfe alle Moduspaare mit und ohne Bestätigung sowie im Stillstand (SIA-11).

    Args:
        mode: Ausgangsmodus der unabhängigen Versuche.
    """
    for target in Mode:
        for stationary in (False, True):
            model = ModeModel(mode)
            assert not model.request(
                target, confirmed=False, stationary=stationary, fault_present=False
            )
            assert model.mode == mode
            pair = {mode, target}
            allowed = (
                pair in ({REFERENCE, SHADOW}, {SHADOW, PRIMARY})
                or (stationary and pair == {SERVICE, REFERENCE})
                or (mode == FAILSAFE and target in DRIVING)
            )
            assert (
                model.request(target, confirmed=True, stationary=stationary, fault_present=False)
                == allowed
            )
            assert model.mode == (target if allowed else mode)


def assess_delay(
    measured_ms: float,
    limit_ms: float,
    resolution_ms: float,
    uncertainty_ms: float | None,
    *,
    strict: bool = False,
) -> str:
    """Bewerte ein Zeitintervall gemäß Prüfplan AP03c.

    Args:
        measured_ms: Dauer auf gemeinsamer Zeitachse in Millisekunden.
        limit_ms: Obergrenze in Millisekunden.
        resolution_ms: Raster der Erfassung in Millisekunden.
        uncertainty_ms: Gesamtunsicherheit in Millisekunden, None bei fehlender Angabe.
        strict: Bei wahr muss die Dauer strikt unter der Grenze liegen.

    Returns:
        Ergebnis als bestanden, verfehlt oder offen bei unzureichendem Nachweis.
    """
    if uncertainty_ms is None or not all(
        math.isfinite(value) for value in (measured_ms, limit_ms, resolution_ms, uncertainty_ms)
    ):
        return "offen"
    if measured_ms < 0 or limit_ms <= 0 or uncertainty_ms < 0 or not 0 < resolution_ms <= 10:
        return "offen"
    within_limit = lt if strict else le
    if within_limit(measured_ms + uncertainty_ms, limit_ms):
        return "bestanden"
    if not within_limit(measured_ms - uncertainty_ms, limit_ms):
        return "verfehlt"
    return "offen"


def test_measurement_uncertainty_can_prevent_acceptance() -> None:
    """Unterscheide strikte und inklusive Grenzen sowie uneindeutige Intervalle (SIA-01/03/12/13)."""
    assert assess_delay(19, 20, 1, 1, strict=True) == "offen"
    assert assess_delay(21, 20, 1, 1, strict=True) == "verfehlt"
    assert assess_delay(48, 50, 1, 1, strict=True) == "bestanden"
    assert assess_delay(49, 50, 1, 1) == "bestanden"
    assert assess_delay(240, 250, 10, 10) == "bestanden"
    assert assess_delay(242.4, 250, 10, None) == "offen"
    assert assess_delay(-1, 50, 1, 1) == "offen"
    assert assess_delay(math.nan, 50, 1, 1) == "offen"
    assert assess_delay(242.4, 250, 80, 1) == "offen"


def test_gateway_zero_does_not_trigger_a_source_timeout() -> None:
    """Prüfe D-11 bei 20 Sendephasen und zehn Prüfphasen ohne reale Zeitmessung."""
    for send_phase_ms in range(20):
        frame_times_ms = range(send_phase_ms, 400, 20)
        first_zero_ms = next(time_ms for time_ms in frame_times_ms if time_ms >= 300)
        assert first_zero_ms - 20 < 300 <= first_zero_ms < 320
        for check_phase_ms in range(10):
            drive = ModeModel(PRIMARY)
            for now_ms in range(check_phase_ms, 400, 10):
                last_frame_ms = max(
                    (time_ms for time_ms in frame_times_ms if time_ms <= now_ms), default=None
                )
                if last_frame_ms is None:
                    assert drive.source(None, None) is None
                    continue
                assert drive.source(None, now_ms - last_frame_ms) == "can"
                if last_frame_ms >= first_zero_ms:
                    assert now_ms - first_zero_ms < 10
                    break
            else:
                pytest.fail("Der Fahrkern hat keinen Nullframe beobachtet.")


def test_coarse_telemetry_does_not_close_hardware_evidence() -> None:
    """Halte Abbrüche und grobe 0x220-Beobachtungen getrennt von SIA-03/12-Nachweisen."""
    archive = Path(__file__).resolve().parents[1] / "validation/Stoppzeiten/20261227/laeufe.json"
    runs = json.loads(archive.read_text(encoding="utf-8"))
    samples: dict[str, list[float]] = {"b": [], "c": []}
    aborted = set()
    for name, run in runs.items():
        result = run["auswertung"]
        if result["status"] == "abgebrochen":
            aborted.add(name)
            continue
        assert result["status"] == "bestanden"
        case = result["fall"]
        samples[case].append(result["stopp_ms"])
        assert result["luecke_220_ms"] == 80
        if case == "c":
            assert assess_delay(result["stopp_ms"], 250, result["luecke_220_ms"], None) == "offen"
    assert aborted == {"f43b_2", "f43b_3"}
    assert sorted(samples["b"]) == [0.4, 17.4, 72.5]
    assert samples["c"] == [242.4] * 3


def test_pack_voltage_hides_a_weak_cell() -> None:
    """Zeige mit synthetischen Werten, warum SIA-08 keine Zellüberwachung belegt (OP-13)."""
    balanced_mv = (3400, 3400, 3400)
    unbalanced_mv = (2600, 3800, 3800)
    assert min(unbalanced_mv) < min(balanced_mv)
    assert sum(unbalanced_mv) == sum(balanced_mv) == 10200
    assert sum(unbalanced_mv) > 9800


@dataclass(frozen=True)
class ShutdownRecord:
    """Trenne synthetische Beobachtungen eines Abschaltversuchs nach OP-13."""

    cell_voltages_mv: tuple[int | None, ...] = (3400, 3400, 3400)
    pack_voltage_mv: int | None = 10200
    shutdown_confirmed: bool = True
    load_disconnected: bool = True

    def missing_evidence(self) -> set[str]:
        """Benenne fehlende Nachweise unabhängig von der Motorsperre.

        Returns:
            Fehlende Beobachtungen. Vollständigkeit allein gibt keinen Akku frei.
        """
        missing = set()
        if len(self.cell_voltages_mv) != 3 or None in self.cell_voltages_mv:
            missing.add("cells")
        if self.pack_voltage_mv is None:
            missing.add("pack")
        if not self.shutdown_confirmed:
            missing.add("shutdown")
        if not self.load_disconnected:
            missing.add("isolation")
        return missing


@pytest.mark.parametrize(
    ("record", "missing"),
    [
        (ShutdownRecord(), set()),
        (ShutdownRecord(cell_voltages_mv=(3400, None, 3400)), {"cells"}),
        (ShutdownRecord(pack_voltage_mv=None), {"pack"}),
        (ShutdownRecord(shutdown_confirmed=False), {"shutdown"}),
        (ShutdownRecord(load_disconnected=False), {"isolation"}),
        (ShutdownRecord((), None, False, False), {"cells", "pack", "shutdown", "isolation"}),
    ],
)
def test_shutdown_and_isolation_require_separate_evidence(
    record: ShutdownRecord, missing: set[str]
) -> None:
    """Prüfe Ausfall von Messung, Pi-Bestätigung und Lasttrennung separat (SIA-09).

    Args:
        record: Synthetisches Protokoll nach einer Abschaltanforderung.
        missing: Erwartete fehlende Nachweise.
    """
    assert record.missing_evidence() == missing
