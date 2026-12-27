"""Sperren in cliff_safety_node.py und Messprogramm zu T-07, ohne ROS 2.

rclpy ist durch Attrappen ersetzt. T-07 (cliff_latency_test.py) laeuft gegen den echten
Sicherheitsknoten und gegen gestoerte Fassungen davon. Der Nachweis zu SIA-01 entsteht
erst mit T-07 am Roboter.
"""

import importlib.util
import inspect
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest
import test_dashboard_deadman as deadman

MANUAL = "/dashboard_cmd_vel"
NAV = "/nav_cmd_vel"
RAW_NAV = "/cmd_vel_nav"
SCRIPTS = Path(__file__).parents[1] / "amr" / "scripts"


@dataclass
class Vector3:
    """Bilde die drei Komponenten eines ROS-Vektors ab."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0


@dataclass
class Twist:
    """Bilde lineare und rotatorische Geschwindigkeit ab."""

    linear: Vector3 = field(default_factory=Vector3)
    angular: Vector3 = field(default_factory=Vector3)


@dataclass
class Bool:
    """Trage eine binäre Sensormeldung."""

    data: bool = False


@dataclass
class String:
    """Trage den Namen der Audiomeldung."""

    data: str = ""


@dataclass
class Range:
    """Gib den Frontabstand in Metern an."""

    range: float = 0.0


@dataclass
class GoalStatusArray:
    """Bündle die Zustände einer Nav2-Aktion."""

    status_list: list = field(default_factory=list)


# Zahlenwerte aus action_msgs/msg/GoalStatus
ACCEPTED, EXECUTING, CANCELING, SUCCEEDED, CANCELED, ABORTED = range(1, 7)
GoalStatus = SimpleNamespace(
    STATUS_ACCEPTED=ACCEPTED, STATUS_EXECUTING=EXECUTING, STATUS_CANCELING=CANCELING
)


class FakeNode:
    """Merkt sich Callbacks und gesendete Nachrichten je Topic."""

    def __init__(self, _name):
        self.callbacks, self.sent, self.timers, self.logs = {}, {}, [], []

    def create_subscription(self, _type, topic, callback, _qos, raw=False):
        """Registriere den Empfang eines ROS-Topics."""
        self.callbacks[topic] = callback

    def create_service(self, _type, name, callback):
        """Registriere einen Dienst für direkte Testaufrufe."""
        self.callbacks[name] = callback

    def create_publisher(self, _type, topic, _qos):
        """Sammle die Ausgaben eines Topics in ihrer Reihenfolge."""
        messages = self.sent.setdefault(topic, [])
        return SimpleNamespace(publish=messages.append)

    def create_timer(self, period, callback):
        """Übernimm den Prüftakt der Originalimplementierung."""
        self.timers.append((period, callback))

    def get_logger(self):
        """Sammle alle Logmeldungen für die Auswertung."""
        log = self.logs.append
        return SimpleNamespace(info=log, warn=log, error=log)


def load(name: str) -> ModuleType:
    """Laedt ein Skript aus amr/scripts gegen die Attrappen."""
    spec = importlib.util.spec_from_file_location(f"{name}_under_test", SCRIPTS / f"{name}.py")
    assert spec and spec.loader
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


def twist(velocity_x_mps: float = 0.0, yaw_rate_radps: float = 0.0) -> Twist:
    """Erzeuge einen Fahrbefehl mit Längsgeschwindigkeit in m/s und Gierrate in rad/s."""
    return Twist(Vector3(x=velocity_x_mps), Vector3(z=yaw_rate_radps))


FORWARD, REVERSE, TURN, STOP = twist(0.1), twist(-0.1), twist(0.0, 0.5), twist()


class Robot:
    """Knoten mit virtueller Uhr. Der Timer laeuft mit 20 Hz wie im Betrieb."""

    def __init__(self, node):
        self.node, self.now_s = node, 1000.0
        self.cliff: bool | None = None
        self.distance_m: float | None = None  # None: Topic kommt nicht
        self.navigator = True
        self.goals: dict[str, SimpleNamespace] = {}  # False: bt_navigator ausgefallen
        ((period, self.tick),) = node.timers
        assert period == 0.05

    @property
    def cmd_vel(self) -> list[Twist]:
        """Liefere alle Ausgaben seit dem letzten Zurücksetzen."""
        return self.node.sent["/cmd_vel"]

    def run(self, duration_s: float) -> None:
        """Simuliere die Sensoren und den Timer in Schritten von 50 ms."""
        for step in range(round(duration_s / 0.05)):
            self.now_s += 0.05
            if self.cliff is not None:
                self.node.callbacks["/cliff"](Bool(self.cliff))
            if self.distance_m is not None and step % 2 == 0:
                self.node.callbacks["/range/front"](Range(self.distance_m))
            self.send_feedback()
            self.tick()

    def send_feedback(self) -> None:
        """Melde die Ziel-ID des aktiven Navigators wie im Action-Protokoll."""
        if self.navigator:
            for action, goal_id in self.goals.items():
                self.node.callbacks[f"/{action}/_action/feedback"](SimpleNamespace(goal_id=goal_id))

    def nav_goals(
        self, *status: int, action: str = "navigate_to_pose", goal_number: int = 1
    ) -> None:
        """Sende Status und gegebenenfalls Rückmeldung für dieselbe Ziel-ID."""
        goals = GoalStatusArray()
        self.goals.pop(action, None)
        for index, state in enumerate(status):
            goal_id = SimpleNamespace(uuid=(goal_number + index).to_bytes(16))
            goals.status_list.append(
                SimpleNamespace(status=state, goal_info=SimpleNamespace(goal_id=goal_id))
            )
            if state in (ACCEPTED, EXECUTING):
                self.goals[action] = goal_id
        self.node.callbacks[f"/{action}/_action/status"](goals)
        self.send_feedback()

    @property
    def now_ns(self) -> int:
        """Liefere den simulierten DDS-Zeitstempel in Nanosekunden."""
        return round(self.now_s * 1_000_000_000)

    def release(self) -> SimpleNamespace:
        """Rufe den registrierten Dienst zur Übergabe an Nav2 auf."""
        return self.node.callbacks["~/release_to_nav"](object(), SimpleNamespace())

    def drive(self, command: Twist, topic: str = NAV, sent_ns: int | None = None) -> list[Twist]:
        """Sendet einen Fahrbefehl und liefert, was davon auf /cmd_vel ankommt."""
        self.cmd_vel.clear()
        if sent_ns is None:
            self.node.callbacks[topic](command)
        else:
            self.node.callbacks[topic](command, {"source_timestamp": sent_ns})
        return list(self.cmd_vel)


@pytest.fixture
def robot(monkeypatch: pytest.MonkeyPatch) -> Robot:
    """Lade die ROS-Attrappen und starte mit einem aktiven Ziel."""

    def module(name, **members):
        fake = ModuleType(name)
        fake.__dict__.update(members)
        monkeypatch.setitem(sys.modules, name, fake)

    module("std_srvs")
    module("std_srvs.srv", Trigger=object)
    module("rclpy")
    module("rclpy.duration", Duration=object)
    module("rclpy.executors", ExternalShutdownException=type("Shutdown", (Exception,), {}))
    module("rclpy.node", Node=FakeNode)
    module(
        "rclpy.qos",
        QoSProfile=lambda **kwargs: kwargs,
        ReliabilityPolicy=SimpleNamespace(BEST_EFFORT=1, RELIABLE=2),
        DurabilityPolicy=SimpleNamespace(TRANSIENT_LOCAL=1),
    )
    module("rclpy.signals", SignalHandlerOptions=object)
    for package, members in (
        ("action_msgs", {"GoalStatus": GoalStatus, "GoalStatusArray": GoalStatusArray}),
        ("geometry_msgs", {"Twist": Twist}),
        ("nav_msgs", {"Odometry": object}),
        ("nav2_msgs", {}),
        ("sensor_msgs", {"Range": Range}),
        ("std_msgs", {"Bool": Bool, "String": String}),
    ):
        module(package)
        module(package + ".msg", **members)

    action = SimpleNamespace(Impl=SimpleNamespace(FeedbackMessage=object))
    module("nav2_msgs.action", NavigateToPose=action, NavigateThroughPoses=action)

    script = load("cliff_safety_node")
    result = Robot(script.CliffSafetyNode())
    monkeypatch.setattr(
        script,
        "time",
        SimpleNamespace(monotonic=lambda: result.now_s, time_ns=lambda: result.now_ns),
    )
    for topic in (NAV, MANUAL, RAW_NAV):
        handler = result.node.callbacks[topic]

        def deliver(message, info=None, handler=handler):
            handler(message, info or {"source_timestamp": result.now_ns})

        result.node.callbacks[topic] = deliver
    result.nav_goals(EXECUTING)
    return result


def ready(robot: Robot) -> None:
    """Prüfe als Positivkontrolle die Fahrt bei gültigen Sensorwerten."""
    robot.cliff, robot.distance_m = False, 1.0
    robot.run(0.2)
    assert robot.drive(FORWARD) == [FORWARD]


@pytest.mark.parametrize("topic", ["/nav_cmd_vel", "/dashboard_cmd_vel"])
def test_forward_requires_both_sensors(robot, topic):
    """Erlaube positive Längsgeschwindigkeit erst mit beiden aktuellen Sensoren."""
    robot.run(2)
    assert robot.drive(FORWARD, topic) == []
    for command in (REVERSE, TURN, STOP):
        assert robot.drive(command, topic) == [command]
    robot.cliff = False
    robot.run(2)
    assert robot.drive(FORWARD, topic) == []
    robot.cliff, robot.distance_m = None, 1.0
    robot.run(2)
    assert robot.drive(FORWARD, topic) == []
    robot.cliff = False
    robot.run(0.1)
    assert robot.drive(FORWARD, topic) == [FORWARD]


@pytest.mark.parametrize("loss", ["cliff", "distance_m"])
@pytest.mark.parametrize("topic", ["/nav_cmd_vel", "/dashboard_cmd_vel"])
def test_sensor_loss_stops_forward_motion(robot, loss, topic):
    """Prüfe den Stopp einer Vorwärtsfahrt bei Ausfall eines Sensors."""
    ready(robot)
    robot.drive(FORWARD, topic)
    setattr(robot, loss, None)
    robot.cmd_vel.clear()
    robot.run(0.4)
    assert robot.cmd_vel == [] and robot.drive(FORWARD, topic) == [FORWARD]
    robot.cmd_vel.clear()
    robot.run(0.25)
    assert robot.cmd_vel == [STOP]  # genau ein Stopp, ohne neuen Fahrbefehl
    assert robot.drive(FORWARD, topic) == []
    assert robot.drive(twist(0.1, 0.5), topic) == []  # Kurve vorwaerts
    for command in (REVERSE, TURN, STOP):
        assert robot.drive(command, topic) == [command]
    name = {"cliff": "/cliff", "distance_m": "/range/front"}[loss]
    assert [line for line in robot.node.logs if f"Wert von {name} seit" in line]


@pytest.mark.parametrize("command", [REVERSE, TURN, STOP])
def test_sensor_loss_preserves_reverse_and_turn(robot, command):
    """Erhalte Rückwärtsfahrt und reine Drehung bei fehlenden Messwerten."""
    ready(robot)
    robot.drive(command)
    robot.cliff = robot.distance_m = None
    robot.cmd_vel.clear()
    robot.run(2)
    assert robot.cmd_vel == [] and robot.drive(command) == [command]


def test_sensor_recovery_does_not_restart_motion(robot: Robot) -> None:
    """Verlange nach Rückkehr der Messwerte einen neuen Fahrbefehl."""
    ready(robot)
    robot.distance_m = None
    robot.run(1)
    robot.cmd_vel.clear()
    robot.distance_m = 1.0
    robot.run(1)
    assert robot.cmd_vel == []  # faehrt erst mit neuem Fahrbefehl weiter
    assert robot.drive(FORWARD) == [FORWARD]
    robot.distance_m = None
    robot.run(1)
    assert robot.cmd_vel[-1] == STOP  # auch der zweite Ausfall stoppt


def test_continuous_sensor_updates_keep_forward_motion_enabled(robot: Robot) -> None:
    """Prüfe eine Minute mit regelmäßig eintreffenden Sensorwerten."""
    ready(robot)
    for _ in range(1200):  # 60 s
        robot.run(0.05)
        assert robot.drive(FORWARD) == [FORWARD]


def test_cliff_blocks_both_directions_after_obstacle(robot: Robot) -> None:
    """Prüfe die strengere Kantensperre nach einem Hindernis."""
    ready(robot)
    robot.distance_m = 0.05
    robot.run(0.1)
    assert robot.drive(FORWARD) == [] and robot.drive(REVERSE) == [REVERSE]
    robot.distance_m = 1.0
    robot.run(0.1)
    robot.cliff = True
    robot.run(0.1)
    for command in (FORWARD, REVERSE, TURN):
        assert robot.drive(command) == []
    robot.cliff = None  # letzter Wert war Kante: Sperre in alle Richtungen bleibt
    robot.run(2)
    assert robot.drive(REVERSE) == [] and robot.node.sent["/audio/play"] == [String("cliff_alarm")]


@pytest.mark.parametrize("terminal_state", [SUCCEEDED, CANCELED, ABORTED])
def test_navigation_stops_on_terminal_status(robot, terminal_state):
    """VZ-20: Der Regler sendet nach dem Ende des Ziels weiter."""
    ready(robot)
    robot.cmd_vel.clear()
    robot.nav_goals(terminal_state)
    assert robot.cmd_vel == [STOP]  # sofort, ohne Nullbefehl aus Nav2
    for command in (FORWARD, REVERSE, TURN):
        assert robot.drive(command) == []
    assert robot.drive(STOP) == [STOP]
    assert len([line for line in robot.node.logs if "ohne aktives Navigationsziel" in line]) == 1
    robot.nav_goals(terminal_state, ACCEPTED)  # aeltere Ziele bleiben in der Liste
    assert robot.drive(FORWARD) == [FORWARD]


@pytest.mark.parametrize("status", [ACCEPTED, EXECUTING])
def test_accepted_and_executing_goals_enable_navigation(robot, status):
    """Akzeptiere nur angenommene und laufende Ziele mit Rückmeldung."""
    ready(robot)
    robot.nav_goals(ABORTED)
    robot.nav_goals(ABORTED, status)
    assert robot.drive(FORWARD) == [FORWARD]


def test_navigation_requires_a_goal(robot: Robot) -> None:
    """Verwirf Bewegungen ohne aktives Ziel."""
    ready(robot)
    robot.nav_goals()
    assert robot.drive(FORWARD) == []


def test_second_action_keeps_navigation_available(robot: Robot) -> None:
    """Berücksichtige beide Nav2-Aktionen unabhängig voneinander."""
    ready(robot)
    robot.nav_goals(EXECUTING, action="navigate_through_poses")
    robot.cmd_vel.clear()
    robot.nav_goals(SUCCEEDED)
    assert robot.cmd_vel == [] and robot.drive(FORWARD) == [FORWARD]
    robot.cmd_vel.clear()
    robot.nav_goals(SUCCEEDED, action="navigate_through_poses")
    assert robot.cmd_vel == [STOP] and robot.drive(FORWARD) == []


def test_goal_end_does_not_interrupt_manual_control(robot: Robot) -> None:
    """Erhalte die manuelle Führung beim Zielabbruch."""
    ready(robot)
    assert robot.drive(FORWARD, "/dashboard_cmd_vel") == [FORWARD]
    robot.cmd_vel.clear()
    robot.nav_goals(ABORTED)
    assert robot.cmd_vel == []  # kein Stopp mitten in der Fahrt mit dem Dashboard
    assert robot.drive(FORWARD) == []  # verwaister Regler bleibt gesperrt
    assert robot.drive(FORWARD, "/dashboard_cmd_vel") == [FORWARD]


def test_active_goal_cannot_override_cliff(robot: Robot) -> None:
    """Prüfe, dass ein laufendes Ziel die Kante nicht überstimmt."""
    ready(robot)
    robot.cliff = True
    robot.run(0.1)
    robot.nav_goals(EXECUTING)
    assert robot.drive(FORWARD) == [] and robot.drive(TURN) == []


def test_navigator_loss_stops_navigation(robot: Robot) -> None:
    """VZ-21: Der bt_navigator stuerzt ab, sein letzter Stand bleibt "aktiv"."""
    ready(robot)
    robot.navigator = False
    robot.cmd_vel.clear()
    robot.run(0.45)
    assert robot.cmd_vel == [] and robot.drive(FORWARD) == [FORWARD]
    robot.cmd_vel.clear()
    robot.run(0.1)
    assert robot.cmd_vel == [STOP]  # ohne neuen Fahrbefehl, hoechstens 0,55 s nach dem Ausfall
    for command in (FORWARD, REVERSE, TURN):
        assert robot.drive(command) == []
    assert robot.drive(STOP) == [STOP]
    assert (
        len([line for line in robot.node.logs if "ohne Rueckmeldung des Navigators" in line]) == 1
    )
    robot.cmd_vel.clear()
    robot.run(5)
    assert robot.cmd_vel == []  # genau ein Stopp
    assert robot.drive(FORWARD, "/dashboard_cmd_vel") == [FORWARD]


def test_navigator_recovery_requires_new_command(robot: Robot) -> None:
    """Fordere nach jedem Ausfall einen neuen Fahrbefehl."""
    ready(robot)
    for outage_count in (1, 2):  # auch der zweite Ausfall stoppt und wird gemeldet
        robot.navigator = False
        robot.run(1)
        assert robot.cmd_vel[-1] == STOP and robot.drive(FORWARD) == []
        assert len([z for z in robot.node.logs if "ohne Rueckmeldung" in z]) == outage_count
        robot.navigator = True
        robot.cmd_vel.clear()
        robot.run(1)
        assert robot.cmd_vel == []  # faehrt erst mit neuem Fahrbefehl weiter
        assert robot.drive(FORWARD) == [FORWARD]


def test_navigator_loss_preserves_manual_control(robot: Robot) -> None:
    """Prüfe, dass der Joystick bei Ausfall des Navigators verfügbar bleibt."""
    ready(robot)
    robot.drive(FORWARD, "/dashboard_cmd_vel")
    robot.navigator = False
    robot.cmd_vel.clear()
    robot.run(2)
    assert robot.cmd_vel == [] and robot.drive(FORWARD) == []
    assert robot.drive(FORWARD, "/dashboard_cmd_vel") == [FORWARD]


def test_feedback_without_goal_is_ignored(robot: Robot) -> None:
    """Verwirf Rückmeldungen zu beendeten Zielen."""
    ready(robot)
    robot.nav_goals(ABORTED)
    robot.node.callbacks["/navigate_to_pose/_action/feedback"](
        SimpleNamespace(goal_id=SimpleNamespace(uuid=bytes(16)))
    )
    assert robot.drive(FORWARD) == []


def test_other_action_feedback_cannot_enable_goal(robot: Robot) -> None:
    """Die Rueckmeldung zu einer Aktion belegt nichts ueber das Ziel der anderen."""
    ready(robot)
    robot.navigator = False
    robot.nav_goals(SUCCEEDED)
    robot.nav_goals(EXECUTING, action="navigate_through_poses")
    assert robot.drive(FORWARD) == []


class Messfahrt:
    """T-07 und Sicherheitsknoten an gemeinsamen Topics, 10-ms-Schritte, einfaches Fahrzeug."""

    def __init__(self, robot, monkeypatch):
        self.robot, self.x, self.v = robot, 0.0, 0.0
        script = load("cliff_latency_test")
        uhr = SimpleNamespace(
            time=lambda: robot.now_s, monotonic=lambda: robot.now_s, sleep=self._schlafen
        )
        monkeypatch.setattr(script, "time", uhr)
        self.test = script.CliffLatencyTest()
        self.sicherheit = dict(robot.node.callbacks)  # fuer Stoerungen austauschbar
        self.gelesen = {}
        self.x_kante = None  # Ort bei der ersten Kantenmeldung

    def _schlafen(self, sekunden):
        self.robot.now_s += sekunden

    def _zustellen(self):
        """Verteilt gesendete Nachrichten, bis keine neuen mehr entstehen."""
        offen = True
        while offen:
            offen = False
            for knoten in (self.robot.node, self.test):
                for topic, gesendet in knoten.sent.items():
                    ab = self.gelesen.get((id(knoten), topic), 0)
                    self.gelesen[id(knoten), topic] = len(gesendet)
                    for msg in gesendet[ab:]:
                        offen = True
                        if topic == "/cmd_vel":
                            self.v = msg.linear.x
                        for callbacks in (self.sicherheit, self.test.callbacks):
                            callbacks.get(topic, lambda _msg: None)(msg)

    def fahren(self, kante_bei_s, dauer_s=3.0):
        """Faehrt los und meldet ab kante_bei_s eine Kante; liefert das Ergebnis von T-07."""
        ((_, watchdog),) = self.test.timers
        for schritt in range(round(dauer_s * 100)):
            self.robot.now_s += 0.01
            self.x += self.v * 0.01
            if schritt % 5 == 0:
                kante = Bool(schritt >= kante_bei_s * 100)
                if kante.data and self.x_kante is None:
                    self.x_kante = self.x
                self.test.callbacks["/cliff"](kante)
                self.sicherheit["/cliff"](kante)
                self.sicherheit["/range/front"](Range(1.0))
                pose = SimpleNamespace(position=Vector3(self.x))
                self.test.callbacks["/odom"](SimpleNamespace(pose=SimpleNamespace(pose=pose)))
                self.sicherheit.get("timer", self.robot.tick)()
            self._zustellen()
            watchdog()
            self._zustellen()
            if self.test.done:
                break
        return self.test.result


@pytest.fixture
def messfahrt(robot, monkeypatch):
    """Verbinde den T-07-Test mit dem Sicherheitsknoten."""
    return Messfahrt(robot, monkeypatch)


def test_t07_accepts_cliff_stop(messfahrt):
    """Prüfe, dass der Sicherheitsknoten den Stopp auslöst."""
    ergebnis = messfahrt.fahren(kante_bei_s=1.0)
    assert ergebnis["result"] == "PASS" and ergebnis["metrics"]["latenz_ms"] == 0.0
    assert messfahrt.x > 0.15 and messfahrt.v == 0.0
    # Der Stopp stammt vom Sicherheitsknoten, T-07 hat selbst nichts auf /cmd_vel gesendet
    assert messfahrt.test.sent["/cmd_vel"] == []
    assert messfahrt.test.sent["/dashboard_cmd_vel"][-1] == STOP


def test_t07_detects_missing_cliff_stop(messfahrt):
    """Der Knoten leitet weiter, reagiert aber nicht auf die Kante (VZ-17)."""
    kante = messfahrt.sicherheit["/cliff"]
    messfahrt.sicherheit["/cliff"] = lambda _msg: kante(Bool(False))
    _nicht_bestanden(messfahrt)


def test_t07_detects_unresponsive_safety_node(messfahrt):
    """Der Knoten haengt ab der Kante: Ein Nullbefehl auf /dashboard_cmd_vel kaeme nicht durch."""
    original = dict(messfahrt.sicherheit)

    def haengt(topic):
        def callback(msg):
            if messfahrt.test.phase in ("wait_odom", "driving"):
                original[topic](msg)

        return callback

    messfahrt.sicherheit = {topic: haengt(topic) for topic in original}
    messfahrt.sicherheit["timer"] = lambda: None
    _nicht_bestanden(messfahrt)


def _nicht_bestanden(messfahrt):
    ergebnis = messfahrt.fahren(kante_bei_s=1.0)
    assert ergebnis["result"] == "FAIL" and ergebnis["metrics"]["latenz_ms"] is None
    assert "kein Nullbefehl des cliff_safety_node" in ergebnis["metrics"]["fehler"]
    # Eigener Stopp nach 100 ms: bei 0,2 m/s 2 cm hinter der Kantenmeldung
    assert messfahrt.v == 0.0 and messfahrt.test.sent["/cmd_vel"][0] == STOP
    assert messfahrt.x - messfahrt.x_kante == pytest.approx(0.02, abs=0.0021)


@pytest.mark.parametrize(("verzug_s", "urteil"), [(0.03, "PASS"), (0.07, "FAIL")])
def test_t07_checks_delayed_stop_against_limit(messfahrt, verzug_s, urteil):
    """Der Knoten verarbeitet die Kante erst nach verzug_s und leitet bis dahin weiter."""
    kante, takt, faellig = messfahrt.sicherheit["/cliff"], messfahrt.test.timers, []

    def verspaetet(msg):
        if msg.data:
            faellig.append(messfahrt.robot.now_s + verzug_s)
        else:
            kante(msg)

    ((periode, watchdog),) = takt

    def schritt():
        if faellig and messfahrt.robot.now_s >= faellig[0] - 1e-6:
            faellig.clear()
            kante(Bool(True))
        else:
            watchdog()

    messfahrt.sicherheit["/cliff"], takt[:] = verspaetet, [(periode, schritt)]
    ergebnis = messfahrt.fahren(kante_bei_s=1.0)
    assert ergebnis["result"] == urteil
    assert ergebnis["metrics"]["latenz_ms"] == pytest.approx(verzug_s * 1000, abs=0.1)


@pytest.mark.parametrize("vorher", [None, False])
def test_t07_prevents_start_on_cliff(messfahrt, vorher):
    """Prüfe den Start mit bereits erkannter Kante."""
    if vorher is not None:
        messfahrt.test.callbacks["/cliff"](Bool(vorher))
    assert messfahrt.fahren(kante_bei_s=0.0) is None
    assert messfahrt.x == 0.0 and messfahrt.test.phase == "wait_odom"
    assert messfahrt.test.sent["/dashboard_cmd_vel"] == []


def test_manual_stop_blocks_following_navigation(robot: Robot) -> None:
    """Prüfe B2 mit laufendem Ziel und frischen Sensoren."""
    ready(robot)
    outputs = []
    for topic, command in (
        ("/dashboard_cmd_vel", REVERSE),
        ("/nav_cmd_vel", FORWARD),
        ("/dashboard_cmd_vel", STOP),
        ("/nav_cmd_vel", FORWARD),
    ):
        outputs.extend(robot.drive(command, topic))
    assert [command.linear.x for command in outputs] == [-0.1, 0.0]


def test_new_goal_cannot_inherit_feedback(robot: Robot) -> None:
    """Verwirf alte Lebenszeichen bei Zielwechsel derselben Aktion."""
    ready(robot)
    robot.nav_goals(SUCCEEDED)
    robot.navigator = False
    robot.nav_goals(EXECUTING, goal_number=2)
    assert robot.drive(FORWARD) == []


def test_cancel_request_stops_navigation(robot: Robot) -> None:
    """Stoppe schon beim Abbruchauftrag, bevor dessen Ergebnis eintrifft."""
    ready(robot)
    robot.cmd_vel.clear()
    robot.nav_goals(CANCELING)
    assert robot.cmd_vel == [STOP]
    assert robot.drive(FORWARD) == []


@pytest.mark.parametrize("nav_first", [False, True])
def test_same_time_manual_takeover(robot: Robot, nav_first: bool) -> None:
    """Prüfe beide Callback-Reihenfolgen mit identischer Empfangszeit."""
    ready(robot)
    if nav_first:
        assert robot.drive(FORWARD) == [FORWARD]
    assert robot.drive(REVERSE, MANUAL) == [REVERSE]
    assert robot.drive(FORWARD) == []
    assert robot.drive(STOP) == []
    robot.run(2)
    assert robot.drive(TURN) == []
    assert robot.drive(STOP, MANUAL) == [STOP]
    robot.run(2)
    assert robot.drive(FORWARD) == []


@pytest.mark.parametrize("previously_blocked", [False, True])
@pytest.mark.parametrize("distance_mm", [99, 100, 140, 141])
@pytest.mark.parametrize("topic", [MANUAL, NAV])
def test_range_hysteresis(
    robot: Robot, previously_blocked: bool, distance_mm: int, topic: str
) -> None:
    """Prüfe die vier Grenzwerte mit der float32-Darstellung von Range.range."""
    ready(robot)
    set_distance = robot.node.callbacks["/range/front"]
    set_distance(Range(0.05 if previously_blocked else 0.3))
    distance_m = struct.unpack("f", struct.pack("f", distance_mm / 1000))[0]
    set_distance(Range(distance_m))
    blocked = distance_mm == 99 or (previously_blocked and distance_mm in (100, 140))
    assert robot.drive(FORWARD, topic) == ([] if blocked else [FORWARD])
    assert robot.drive(REVERSE, topic) == [REVERSE]
    assert robot.drive(TURN, topic) == [TURN]


@pytest.mark.parametrize("topic", ["/cliff", "/emergency_stop"])
def test_hard_block_does_not_release_control(robot: Robot, topic: str) -> None:
    """Halte beide Quellen an und verwerfe während der Sperre erzeugte Befehle."""
    ready(robot)
    robot.drive(REVERSE, MANUAL)
    robot.cmd_vel.clear()
    robot.node.callbacks[topic](Bool(True))
    assert robot.cmd_vel == [STOP]
    assert robot.drive(FORWARD) == [] and robot.drive(REVERSE, MANUAL) == []
    robot.drive(STOP, MANUAL)
    assert not robot.release().success
    robot.node.callbacks["/range/front"](Range(0.141))
    assert robot.drive(TURN, MANUAL) == []
    sent_ns = robot.now_ns
    robot.now_s += 0.01
    robot.node.callbacks[topic](Bool(False))
    assert robot.cmd_vel == []
    robot.run(0.1)
    assert robot.cmd_vel == []
    assert robot.drive(FORWARD) == []
    assert robot.drive(REVERSE, MANUAL, sent_ns) == []
    assert robot.drive(REVERSE, MANUAL) == [REVERSE]


def test_only_new_navigation_after_explicit_release(robot: Robot) -> None:
    """Verlange einen neuen Reglerbefehl und ein danach erzeugtes Glättertelegramm."""
    ready(robot)
    assert not robot.release().success
    assert robot.drive(REVERSE, MANUAL) == [REVERSE]
    assert not robot.release().success
    assert robot.drive(STOP, MANUAL) == [STOP]
    assert robot.drive(FORWARD, RAW_NAV) == []
    assert robot.drive(FORWARD) == []
    released_ns = robot.now_ns
    assert robot.release().success
    assert not robot.release().success
    robot.run(0.1)
    assert robot.cmd_vel == []
    assert robot.drive(FORWARD, RAW_NAV, released_ns) == []
    assert robot.drive(FORWARD) == []
    assert robot.drive(STOP, RAW_NAV) == []
    assert robot.drive(FORWARD) == []
    assert robot.drive(FORWARD, RAW_NAV) == []
    assert robot.drive(FORWARD, NAV, released_ns + 1) == []
    assert robot.drive(FORWARD, NAV, 0) == []
    robot.run(0.05)
    assert robot.drive(FORWARD) == [FORWARD]
    assert robot.drive(REVERSE, MANUAL) == [REVERSE]
    assert robot.drive(FORWARD) == []


@pytest.mark.parametrize("fault", ["goal", "feedback", "obstacle", "sensor"])
def test_failed_release_does_not_arm_navigation(robot: Robot, fault: str) -> None:
    """Fordere nach einer abgelehnten Übergabe eine neue bewusste Freigabe."""
    ready(robot)
    robot.drive(STOP, MANUAL)
    if fault == "goal":
        robot.nav_goals(CANCELED)
    elif fault == "feedback":
        robot.navigator = False
    elif fault == "obstacle":
        robot.distance_m = 0.09
    else:
        robot.distance_m = None
    robot.run(0.6)
    assert not robot.release().success
    robot.distance_m, robot.navigator = 1.0, True
    robot.nav_goals(EXECUTING)
    robot.run(0.1)
    assert robot.drive(FORWARD, RAW_NAV) == []
    assert robot.drive(FORWARD) == []
    assert robot.release().success


def test_blocked_manual_takeover_stops_previous_navigation(robot: Robot) -> None:
    """Verhindere das Weiterlaufen des alten Nav2-Befehls bei blockierter Übernahme."""
    ready(robot)
    robot.node.callbacks["/range/front"](Range(0.09))
    assert robot.drive(REVERSE) == [REVERSE]
    assert robot.drive(FORWARD, MANUAL) == [STOP]
    assert robot.drive(REVERSE) == []


def test_old_feedback_cannot_authorize_new_goal(robot: Robot) -> None:
    """Ignoriere verspätete Rückmeldungen einer anderen Ziel-ID derselben Aktion."""
    ready(robot)
    old_id = robot.goals["navigate_to_pose"]
    robot.navigator = False
    robot.nav_goals(EXECUTING, goal_number=2)
    robot.node.callbacks["/navigate_to_pose/_action/feedback"](SimpleNamespace(goal_id=old_id))
    assert robot.drive(FORWARD) == []
    robot.navigator = True
    robot.send_feedback()
    assert robot.drive(FORWARD) == [FORWARD]


@pytest.mark.parametrize("age_ms", [499, 500, 501])
def test_feedback_age_limit(robot: Robot, age_ms: int) -> None:
    """Prüfe die Navigatorgrenze unabhängig von einer Vorwärtssperre."""
    ready(robot)
    robot.now_s += age_ms / 1000
    assert robot.drive(TURN) == ([TURN] if age_ms <= 500 else [])


@pytest.mark.parametrize("with_observer", [False, True])
@pytest.mark.parametrize("phase_ms", [0, 1, 25, 49])
def test_deadman_stops_output_despite_continuing_navigation(
    robot: Robot, monkeypatch: pytest.MonkeyPatch, phase_ms: int, with_observer: bool
) -> None:
    """Prüfe AP01 bis zum gefilterten Ausgang bei weiter sendendem Nav2."""
    ready(robot)
    loader = inspect.unwrap(deadman.load_script)(monkeypatch)
    bridge = deadman.BridgeProbe(loader("dashboard_bridge"))
    timeline: list[tuple[int, Twist]] = []

    def publish(command: Twist) -> None:
        robot.node.callbacks[MANUAL](twist(command.linear.x, command.angular.z))

    bridge.node.pub_cmd_vel.publish.side_effect = publish
    bridge.send(bridge.controller, {**deadman.COMMAND, "linear_x": -0.1, "angular_z": 0.0})
    assert robot.cmd_vel[-1] == REVERSE
    robot.cmd_vel.clear()
    for elapsed_ms in range(0, 1000, 50):
        if with_observer and elapsed_ms and elapsed_ms % 200 == 0:
            bridge.send(bridge.observer, deadman.HEARTBEAT)
        robot.node.callbacks[NAV](FORWARD)
        bridge.advance(50, phase_ms)
        robot.run(0.05)
        timeline.extend((elapsed_ms + phase_ms, command) for command in robot.cmd_vel)
        robot.cmd_vel.clear()
    assert timeline[0][0] == 300 + (phase_ms or 50) < 500
    assert all(command == STOP for _, command in timeline)


@pytest.mark.parametrize("block", ["/cliff", "/emergency_stop"])
@pytest.mark.parametrize("manual_first", [False, True])
@pytest.mark.parametrize("manual_command", [FORWARD, REVERSE, TURN, STOP, twist(0.1, 0.5)])
@pytest.mark.parametrize("nav_command", [FORWARD, REVERSE, TURN, STOP, twist(-0.1, -0.5)])
def test_safety_has_priority(
    robot: Robot, block: str, manual_first: bool, manual_command: Twist, nav_command: Twist
) -> None:
    """Prüfe 100 lokale Kombinationen von Sperre, Reihenfolge und Befehlen."""
    ready(robot)
    robot.cmd_vel.clear()
    robot.node.callbacks[block](Bool(True))
    assert robot.cmd_vel == [STOP]
    sequence = [(MANUAL, manual_command), (NAV, nav_command)]
    for topic, command in sequence if manual_first else reversed(sequence):
        robot.node.callbacks[topic](command)
    robot.tick()
    assert robot.cmd_vel == [STOP, STOP]
    robot.cmd_vel.clear()
    robot.node.callbacks[block](Bool(False))
    robot.run(0.1)
    assert robot.cmd_vel == []
    assert robot.drive(FORWARD) == []


def test_release_rejects_delayed_motion_after_first_valid_command(robot: Robot) -> None:
    """Verwerfe verspätete Fahrbefehle auch nach der ersten gültigen Ausgabe."""
    ready(robot)
    robot.drive(STOP, MANUAL)
    old_ns = robot.now_ns
    assert robot.release().success
    robot.run(0.05)
    robot.drive(FORWARD, RAW_NAV)
    robot.run(0.05)
    assert robot.drive(FORWARD) == [FORWARD]
    assert robot.drive(REVERSE, NAV, old_ns) == []
    assert robot.drive(REVERSE, MANUAL, old_ns) == []


def test_hard_block_invalidates_pending_controller_command(robot: Robot) -> None:
    """Verlange nach Notstopp einen nach der Freigabe erzeugten Reglerbefehl."""
    ready(robot)
    robot.drive(STOP, MANUAL)
    assert robot.release().success
    robot.run(0.05)
    robot.drive(FORWARD, RAW_NAV)
    robot.node.callbacks["/emergency_stop"](Bool(True))
    robot.run(0.1)
    robot.node.callbacks["/emergency_stop"](Bool(False))
    robot.run(0.05)
    assert robot.drive(FORWARD) == []
    robot.drive(FORWARD, RAW_NAV)
    robot.run(0.05)
    assert robot.drive(FORWARD) == [FORWARD]


def test_releasing_one_hard_block_keeps_other_active(robot: Robot) -> None:
    """Prüfe, dass ein freier Abstands- oder Kantenwert den Notstopp nicht aufhebt."""
    ready(robot)
    robot.node.callbacks["/emergency_stop"](Bool(True))
    robot.node.callbacks["/cliff"](Bool(True))
    robot.run(0.1)  # Sensor meldet wieder freie Kante, der Notstopp bleibt.
    assert robot.drive(TURN) == []
    assert robot.drive(STOP, MANUAL) == []
    assert not robot.release().success
    assert robot.drive(REVERSE, MANUAL) == []
    robot.node.callbacks["/emergency_stop"](Bool(False))
    robot.run(0.05)
    assert robot.drive(REVERSE, MANUAL) == [REVERSE]


@pytest.mark.parametrize("distance_m", [float("nan"), float("inf"), -float("inf")])
def test_invalid_range_cannot_enable_handover(robot: Robot, distance_m: float) -> None:
    """Verlange einen verwertbaren Frontabstand für die Rückgabe."""
    ready(robot)
    robot.cmd_vel.clear()
    robot.node.callbacks["/range/front"](Range(distance_m))
    assert robot.cmd_vel == [STOP]
    robot.drive(STOP, MANUAL)
    robot.node.callbacks["/range/front"](Range(distance_m))
    assert not robot.release().success
    assert robot.drive(FORWARD, MANUAL) == []


def test_new_nav_input_after_hard_block(robot: Robot) -> None:
    """Prüfe Wiederanfahrt nach Kante auch bei alleiniger Navigation."""
    ready(robot)
    robot.node.callbacks["/cliff"](Bool(True))
    robot.cmd_vel.clear()
    robot.run(0.1)
    assert robot.cmd_vel == []
    assert robot.drive(FORWARD) == []
    assert robot.drive(FORWARD, RAW_NAV) == []
    robot.run(0.05)
    assert robot.drive(FORWARD) == [FORWARD]


@pytest.mark.parametrize("topic", [NAV, MANUAL])
@pytest.mark.parametrize("command", [REVERSE, TURN])
def test_new_front_obstacle_preserves_escape(robot: Robot, topic: str, command: Twist) -> None:
    """Prüfe den Übergang auf 99 mm während Rückwärtsfahrt oder Drehung."""
    ready(robot)
    assert robot.drive(command, topic) == [command]
    robot.cmd_vel.clear()
    robot.node.callbacks["/range/front"](Range(0.099))
    assert robot.cmd_vel == []
    assert robot.drive(FORWARD, topic) == [STOP]


def test_faster_controller_does_not_starve_smoother(robot: Robot) -> None:
    """Lasse den Glätter nach dem ersten von zwei neuen Reglerbefehlen zu."""
    ready(robot)
    robot.drive(STOP, MANUAL)
    assert robot.release().success
    robot.run(0.05)
    robot.drive(FORWARD, RAW_NAV)
    smoothed_ns = robot.now_ns + 1
    robot.run(0.05)
    robot.drive(FORWARD, RAW_NAV)
    assert robot.drive(FORWARD, NAV, smoothed_ns) == [FORWARD]


def test_repeated_estop_keeps_command_blocked(robot: Robot) -> None:
    """Halte bei wiederholter Notstoppmeldung die Sperre und die zyklische Null."""
    ready(robot)
    robot.cmd_vel.clear()
    for _ in range(2):
        robot.node.callbacks["/emergency_stop"](Bool(True))
    robot.tick()
    assert robot.cmd_vel == [STOP, STOP]
    assert robot.drive(REVERSE, MANUAL) == []
