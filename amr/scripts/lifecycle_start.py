"""Lifecycle-Knoten beim Start zuverlaessig aktivieren (Baustein fuer Startdateien, laeuft im launch-Prozess).

Das uebliche Muster aktiviert einen Knoten nach dem Ereignis configuring -> inactive. Es kommt als einzelne
Nachricht auf <knoten>/transition_event an. Kennt der Knoten den Leser in launch beim Senden noch nicht, geht sie
verloren und der Knoten bleibt "inactive" (gemessen am 27.12.2026 unter ROS 2 Lyrical: rund 1 % der Starts, unter
Jazzy nicht aufgetreten).

Hier entscheidet stattdessen der abgefragte Zustand: unconfigured -> configure, inactive -> activate, bis der Knoten
einmal aktiv war. Fehlt eine Antwort, wird der Zustand neu abgefragt. Danach greift nichts mehr ein, der Knoten
laesst sich also von aussen deaktivieren.
"""

import threading
import time

import launch.logging
from launch.actions import RegisterEventHandler
from launch.event_handlers import OnProcessStart
from launch_ros.ros_adapters import get_ros_node
from lifecycle_msgs.msg import State, Transition
from lifecycle_msgs.srv import ChangeState, GetState

ANSWER_TIMEOUT_S = 2.0  # Danach gilt eine Antwort als verloren
POLL_S = 0.1  # Abstand der Abfragen, zugleich Reaktionszeit auf das Ende von launch
WARN_AFTER_S = 10.0  # Meldung, falls der Knoten dann noch nicht aktiv ist
MAX_REFUSALS = 3  # So oft darf der Knoten einen Uebergang ablehnen
REFUSAL_PAUSE_S = 1.0

NEXT_TRANSITION = {
    State.PRIMARY_STATE_UNCONFIGURED: (Transition.TRANSITION_CONFIGURE, "configure"),
    State.PRIMARY_STATE_INACTIVE: (Transition.TRANSITION_ACTIVATE, "activate"),
}


class _Stopped(Exception):
    """launch faehrt herunter oder der Prozess des Knotens ist beendet."""


class _Activation:
    def __init__(self, action, context):
        self._action = action
        self._context = context
        self._name = action.node_name
        self._log = launch.logging.get_logger("lifecycle_start")
        node = get_ros_node(context)
        self._get = node.create_client(GetState, f"{self._name}/get_state")
        self._change = node.create_client(ChangeState, f"{self._name}/change_state")

    def _check(self):
        if self._context.is_shutdown or self._action.return_code is not None:
            raise _Stopped

    def _pause(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self._check()
            time.sleep(min(POLL_S, seconds))

    def _call(self, client, request):
        """Antwort des Dienstes oder None, wenn er noch fehlt oder nicht antwortet."""
        self._check()
        if not client.service_is_ready():
            return None
        done = threading.Event()
        future = client.call_async(request)
        future.add_done_callback(lambda _: done.set())
        end = time.monotonic() + ANSWER_TIMEOUT_S
        while not done.wait(POLL_S):
            self._check()
            if time.monotonic() > end:
                client.remove_pending_request(future)
                self._log.warning(f"{self._name}: keine Antwort von {client.srv_name}")
                return None
        return future.result()

    def _activate(self):
        start = time.monotonic()
        refusals = 0
        warned = False
        while True:
            answer = self._call(self._get, GetState.Request())
            state = answer.current_state if answer else None
            if state and state.id == State.PRIMARY_STATE_ACTIVE:
                self._log.info(f"{self._name}: aktiv nach {time.monotonic() - start:.1f} s")
                return
            if state and state.id == State.PRIMARY_STATE_FINALIZED:
                self._log.error(f"{self._name}: beendet, wird nicht aktiviert")
                return
            if not warned and time.monotonic() - start > WARN_AFTER_S:
                warned = True
                label = state.label if state else "unbekannt"
                self._log.warning(f"{self._name}: noch nicht aktiv, Zustand {label}")
            if not state or state.id not in NEXT_TRANSITION:
                self._pause(POLL_S)
                continue
            request = ChangeState.Request()
            request.transition.id, label = NEXT_TRANSITION[state.id]
            answer = self._call(self._change, request)
            if not answer:
                self._pause(POLL_S)
            elif not answer.success:
                refusals += 1
                if refusals >= MAX_REFUSALS:
                    self._log.error(
                        f"{self._name}: {label} {refusals}-mal abgelehnt, bleibt {state.label}"
                    )
                    return
                self._pause(REFUSAL_PAUSE_S)

    def run(self):
        try:
            self._activate()
        except _Stopped:
            pass
        except Exception as error:
            # Beim Herunterfahren schliesst launch_ros den ROS-Kontext, auch waehrend eines Aufrufs.
            if not self._context.is_shutdown:
                self._log.error(f"{self._name}: Aktivieren abgebrochen: {error!r}")


def activate_on_start(action):
    """Aktion fuer die Startdatei, vor dem LifecycleNode einfuegen. Ohne dessen Start geschieht nichts."""

    def on_start(event, context):
        activation = _Activation(action, context)
        context.add_completion_future(context.asyncio_loop.run_in_executor(None, activation.run))

    return RegisterEventHandler(OnProcessStart(target_action=action, on_start=on_start))
