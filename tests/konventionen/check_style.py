"""Prüfe die lokalen Stilregeln mit kleinen unabhängigen Gegenproben für AP00."""

import os
import runpy
import subprocess
from pathlib import Path

import pytest

PYTHON_SAMPLE = '''"""Werte Wegmessungen in SI-Einheiten aus."""


class WheelSample:
    """Stelle eine Wegmessung bereit."""

    def read_speed(self) -> float:
        """Liefere die Prüfgeschwindigkeit in m/s."""
        return 0.1

    def read_distance(self, distance_mm: int) -> float:
        """Rechne einen Abstand in Meter um.

        Args:
            distance_mm: Abstand in Millimetern.

        Returns:
            Abstand in Metern.
        """
        measured_m = distance_mm / 1000.0
        return measured_m


def read_sample() -> float:
    """Liefere einen Prüfwert in Metern."""
    return 0.1
'''

CPP_SAMPLE = """namespace wheel_data {
constexpr int max_speed_mps = 2;
struct WheelSample {
    int distance_mm;
};
class WheelReader {
  public:
    int read_speed(int sample_age_ms) const {
        int current_speed_mps = speed_mps_;
        return current_speed_mps;
    }
  private:
    int speed_mps_;
};
int wheel_read_speed();
} // namespace wheel_data
"""

HEADER_SAMPLE = """/**
 * @file
 * @brief Wegmessung am Rad.
 */
/**
 * @brief Rechne den gemessenen Abstand in Meter um.
 * @param[in] distance_mm Abstand in Millimetern.
 * @return Abstand in Metern.
 */
double wheel_distance_m(int distance_mm);
"""


def _check_file(path: Path, source: str, expected_error: str = "") -> None:
    """Prüfe den Make-Aufruf und bei Ablehnung auch den konkreten Grund.

    Args:
        path: Temporäre Datei mit passender Endung für den Sprachmodus.
        source: Quelltext der unabhängigen Probe.
        expected_error: Erwartete Diagnose. Ein leerer Text verlangt Erfolg.
    """
    path.write_text(source, encoding="utf-8")
    # Jeder Aufruf erhält einen eigenen Ausgabeordner, auch bei parallelen Tests.
    environment = os.environ.copy()
    for key in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL"):
        environment.pop(key, None)
    result = subprocess.run(
        ["make", "konventionen", f"SRC={path}", f"OUT={path.parent / 'build'}"],
        env=environment,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if expected_error:
        assert result.returncode != 0, path
        assert expected_error in result.stdout, result.stdout
    else:
        assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("valid", "invalid", "rule"),
    [
        ("WheelSample", "wheel_sample", "N801"),
        ("read_speed", "readSpeed", "N802"),
        ("distance_mm", "distanceMm", "N803"),
        ("measured_m", "measuredM", "N806"),
        ('"""Werte Wegmessungen in SI-Einheiten aus."""', "", "D100"),
        ('"""Stelle eine Wegmessung bereit."""', "", "D101"),
        ('"""Liefere die Prüfgeschwindigkeit in m/s."""', "", "D102"),
        ('"""Liefere einen Prüfwert in Metern."""', "", "D103"),
        ("distance_mm: Abstand", "other_mm: Abstand", "D417"),
    ],
)
def test_python_conventions(tmp_path: Path, valid: str, invalid: str, rule: str) -> None:
    """Erwarte die jeweilige Ruff-Meldung für genau eine geänderte Konvention."""
    assert valid in PYTHON_SAMPLE
    source = PYTHON_SAMPLE.replace(valid, invalid)
    _check_file(tmp_path / "wheel.py", source, rule)


def test_unit_conversion(tmp_path: Path) -> None:
    """Unterscheide formal korrekte Namen und den tatsächlichen Faktor mm zu m."""
    path = tmp_path / "wheel.py"
    _check_file(path, PYTHON_SAMPLE)
    assert runpy.run_path(str(path))["WheelSample"]().read_distance(125) == 0.125
    # Die Stilprüfung akzeptiert auch den falschen Divisor. Der Sollwert bleibt gleich.
    _check_file(path, PYTHON_SAMPLE.replace("1000.0", "100.0"))
    assert runpy.run_path(str(path))["WheelSample"]().read_distance(125) != 0.125


@pytest.mark.parametrize(
    ("valid", "invalid"),
    [
        ("wheel_data", "wheelData"),
        ("WheelReader", "wheel_reader"),
        ("WheelSample", "wheel_sample"),
        ("wheel_read_speed", "wheelReadSpeed"),
        ("int read_speed", "int readSpeed"),
        ("max_speed_mps", "maxSpeedMps"),
        ("distance_mm", "distanceMm"),
        ("speed_mps_", "wheelSpeed_"),
        ("speed_mps_", "wheel_speed"),
        ("sample_age_ms", "sampleAgeMs"),
        ("current_speed_mps", "currentSpeedMps"),
    ],
)
def test_cpp_names(tmp_path: Path, valid: str, invalid: str) -> None:
    """Verlange eine Namensdiagnose für die abweichende C++-Schreibweise."""
    assert valid in CPP_SAMPLE
    source = CPP_SAMPLE.replace(valid, invalid)
    _check_file(tmp_path / "wheel.cpp", source, "readability-identifier-naming")


@pytest.mark.parametrize("suffix", [".c", ".cpp"])
def test_function_names(tmp_path: Path, suffix: str) -> None:
    """Prüfe Funktionen und globale Variablen in beiden Sprachmodi."""
    path = tmp_path / f"wheel{suffix}"
    _check_file(path, CPP_SAMPLE if suffix == ".cpp" else "int wheel_read_speed(void);")
    _check_file(path, "int wheelReadSpeed(void);", "readability-identifier-naming")
    _check_file(path, "int distance_mm;")
    _check_file(path, "int distanceMm;", "readability-identifier-naming")


@pytest.mark.parametrize("suffix", [".h", ".hpp"])
def test_header_contract(tmp_path: Path, suffix: str) -> None:
    """Prüfe Doxygen-Verträge mit falschem Parameter und fehlender Dokumentation."""
    path = tmp_path / f"wheel{suffix}"
    _check_file(path, HEADER_SAMPLE)
    _check_file(path, HEADER_SAMPLE.replace("[in] distance_mm", "[in] other_mm"), "other_mm")
    _check_file(path, HEADER_SAMPLE.replace(" * @return Abstand in Metern.", ""), "return type")
    _check_file(path, "/** @file */\nint wheel_read_speed(void);", "is not documented")
