"""Baustein lifecycle_start.py (activate_on_start) mit erzwungenen Fehlern.

Echtes launch und ein nachgestellter Lifecycle-Knoten je Testfall. Braucht ROS 2, deshalb nur im Container
(make test-linux). Den Start mit SLAM Toolbox zeigt erst full_stack.launch.py.
"""

import contextlib
import importlib.util
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    importlib.util.find_spec("launch_ros") is None, reason="braucht ROS 2 (make test-linux)"
)

SCRIPTS = Path(__file__).parents[1] / "amr" / "scripts"
KNOTEN = """import os, signal, sys, time
fall = sys.argv[1]
if fall == "ohne_dienste":
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    time.sleep(60)
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.lifecycle import LifecycleNode, TransitionCallbackReturn
class Knoten(LifecycleNode):
    aufrufe = 0
    def on_configure(self, state):
        self.aufrufe += 1
        print("AUFRUF configure", flush=True)
        if fall == "absturz": os._exit(1)
        if fall == "langsam": time.sleep(5)
        scheitert = fall == "immer" or (fall == "zweimal" and self.aufrufe <= 2)
        return TransitionCallbackReturn.FAILURE if scheitert else TransitionCallbackReturn.SUCCESS
    def on_activate(self, state):
        print("AUFRUF activate", flush=True)
        return super().on_activate(state)
rclpy.init()
try: rclpy.spin(Knoten("knoten"))
except (KeyboardInterrupt, ExternalShutdownException): pass
"""
LAUNCH = """import sys
from launch import LaunchDescription, LaunchService
from launch.actions import EmitEvent, RegisterEventHandler
from launch.event_handlers import OnProcessStart
from launch.events import matches_action
from launch_ros.actions import LifecycleNode
from launch_ros.event_handlers import OnStateTransition
from launch_ros.events.lifecycle import ChangeState
from lifecycle_start import activate_on_start
from rclpy.client import Client
from rclpy.task import Future
fall, programm = sys.argv[1:3]
if fall == "antworten":
    original, bekannt = Client.call_async, set()
    def erste_verlieren(self, anfrage):  # Die Anfrage geht hinaus, die Antwort erreicht niemanden.
        future = original(self, anfrage)
        if self.srv_name in bekannt: return future
        bekannt.add(self.srv_name)
        return Future()
    Client.call_async = erste_verlieren
verloren = fall in ("altes_muster", "ereignis")
knoten = LifecycleNode(executable=sys.executable, arguments=["-u", "-c", programm, fall],
    name="lc_" + fall, namespace="", output="screen",
    remappings=[("~/transition_event", "/verloren_" + fall)] if verloren else [])
def uebergang(nr):
    return EmitEvent(event=ChangeState(lifecycle_node_matcher=matches_action(knoten), transition_id=nr))
start = [activate_on_start(knoten)]
if fall == "altes_muster":
    start = [
        RegisterEventHandler(OnProcessStart(target_action=knoten, on_start=[uebergang(1)])),
        RegisterEventHandler(OnStateTransition(target_lifecycle_node=knoten, start_state="configuring",
            goal_state="inactive", entities=[uebergang(3)])),
    ]
svc = LaunchService()
svc.include_launch_description(LaunchDescription([*start, knoten]))
sys.exit(svc.run())
"""


class Lauf:
    def __init__(self, fall, ordner):
        self.fall = fall
        self.log = ordner / "log"
        with open(self.log, "wb") as f:
            self.prozess = subprocess.Popen(
                [sys.executable, "-u", "-c", LAUNCH, fall, KNOTEN],
                stdout=f,
                stderr=subprocess.STDOUT,
                env={**os.environ, "PYTHONPATH": f"{SCRIPTS}:{os.environ.get('PYTHONPATH', '')}"},
                start_new_session=True,
            )

    def text(self):
        return self.log.read_text(errors="replace")

    def warte(self, meldung, sekunden=20):
        ende = time.monotonic() + sekunden
        while meldung not in self.text() and time.monotonic() < ende:
            time.sleep(0.05)
        assert meldung in self.text(), self.text()

    def aufrufe(self):
        # Nur ganze Ausgabezeilen: Nach einem Absturz druckt launch den Befehl samt Programmtext.
        zeilen = self.text().splitlines()
        return tuple(
            sum(z.endswith(f"] AUFRUF {x}") for z in zeilen) for x in ("configure", "activate")
        )

    def dienst(self, typ, name, anfrage):
        import rclpy

        rclpy.init()
        node = rclpy.create_node("beobachter")
        try:
            client = node.create_client(typ, f"/lc_{self.fall}/{name}")
            assert client.wait_for_service(timeout_sec=5.0)
            future = client.call_async(anfrage)
            rclpy.spin_until_future_complete(node, future, timeout_sec=5.0)
            assert future.done(), f"keine Antwort von {name}"
            return future.result()
        finally:
            node.destroy_node()
            rclpy.shutdown()

    def zustand(self):
        from lifecycle_msgs.srv import GetState

        return self.dienst(GetState, "get_state", GetState.Request()).current_state.label

    def strg_c(self):
        """Strg+C an die ganze Gruppe, Dauer bis zum Ende von launch in Sekunden."""
        t0 = time.monotonic()
        os.killpg(self.prozess.pid, signal.SIGINT)
        self.prozess.wait(10)
        assert "Traceback" not in self.text() and "abgebrochen" not in self.text(), self.text()
        return time.monotonic() - t0

    def ende(self):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(self.prozess.pid, signal.SIGKILL)
        self.prozess.wait()


@pytest.fixture
def lauf(tmp_path):
    laeufe = []

    def start(fall):
        laeufe.append(Lauf(fall, tmp_path))
        return laeufe[-1]

    yield start
    for x in laeufe:
        x.ende()


@pytest.mark.parametrize(
    ("fall", "aufrufe"),
    [
        ("normal", (1, 1)),
        ("ereignis", (1, 1)),  # transition_event kommt nie an
        ("antworten", (1, 1)),  # erste Antwort jedes Dienstes geht verloren
        ("langsam", (1, 1)),  # configure dauert laenger als ANSWER_TIMEOUT_S
        ("zweimal", (3, 1)),  # configure scheitert zweimal
    ],
)
def test_knoten_wird_aktiv(lauf, fall, aufrufe):
    x = lauf(fall)
    x.warte("aktiv nach")
    assert x.zustand() == "active"
    assert x.aufrufe() == aufrufe
    x.strg_c()


def test_gegenprobe_altes_muster_bleibt_inactive(lauf):
    x = lauf("altes_muster")
    x.warte("AUFRUF configure")
    time.sleep(3)
    assert x.zustand() == "inactive"
    assert x.aufrufe() == (1, 0)


def test_nach_drei_ablehnungen_schluss(lauf):
    x = lauf("immer")
    x.warte("configure 3-mal abgelehnt")
    time.sleep(2)
    assert x.aufrufe() == (3, 0)
    assert x.zustand() == "unconfigured"
    assert x.prozess.poll() is None
    x.strg_c()


def test_absturz_des_knotens_beendet_launch(lauf):
    x = lauf("absturz")
    x.prozess.wait(15)
    assert x.aufrufe() == (1, 0)


def test_strg_c_ohne_dienste(lauf):
    x = lauf("ohne_dienste")
    x.warte("process started")
    time.sleep(1.5)
    assert x.strg_c() < 3


def test_deaktivieren_von_aussen_bleibt_bestehen(lauf):
    from lifecycle_msgs.srv import ChangeState

    x = lauf("deaktiviert")
    x.warte("aktiv nach")
    anfrage = ChangeState.Request()
    anfrage.transition.id = 4
    assert x.dienst(ChangeState, "change_state", anfrage).success
    time.sleep(2)
    assert x.zustand() == "inactive"
