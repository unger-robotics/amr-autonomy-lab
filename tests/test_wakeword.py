"""Sprachknoten ohne ROS, Mikrofon, Modellgewichte oder Netzwerk testen."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


class FakeNode:
    def __init__(self, _name):
        self.params = {}
        self.log = Mock()

    def declare_parameter(self, name, value):
        self.params[name] = SimpleNamespace(
            value=value, get_parameter_value=lambda: SimpleNamespace(string_value=value)
        )

    def get_parameter(self, name):
        return self.params[name]

    def get_logger(self):
        return self.log

    def create_publisher(self, *_args):
        return Mock()

    def create_subscription(self, *_args):
        pass

    def create_timer(self, *_args):
        pass


@pytest.mark.parametrize("files", ["missing", "partial", "empty", "complete", "invalid"])
def test_wakeword_start(monkeypatch, tmp_path, files):
    modules = {
        "rclpy": SimpleNamespace(),
        "rclpy.node": SimpleNamespace(Node=FakeNode),
        "rclpy.executors": SimpleNamespace(ExternalShutdownException=RuntimeError),
        "std_msgs": SimpleNamespace(),
        "std_msgs.msg": SimpleNamespace(Bool=bool, String=str),
        "faster_whisper": SimpleNamespace(WhisperModel=Mock()),
        "openwakeword": None,
        "google.genai": None,
    }
    for name, stub in modules.items():
        monkeypatch.setitem(sys.modules, name, stub)
    monkeypatch.setenv("AMR_WAKEWORD_DIR", str(tmp_path))
    path = Path(__file__).resolve().parents[1] / "amr/scripts/voice_command_node.py"
    spec = importlib.util.spec_from_file_location("voice_test", path)
    assert spec is not None and spec.loader is not None
    voice = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(voice)
    monkeypatch.setattr(voice, "shutil", SimpleNamespace(which=lambda _: "arecord"), raising=False)
    monkeypatch.setattr(voice, "threading", SimpleNamespace(Thread=Mock()), raising=False)
    voice.VoiceCommandNode._find_respeaker_device = lambda _: "fake"
    monkeypatch.setattr(voice, "HAS_OWW", True, raising=False)
    monkeypatch.setattr(voice, "OwwModel", Mock(), raising=False)
    if files == "invalid":
        voice.OwwModel.side_effect = ValueError("invalid ONNX")

    wake, mel, emb = [
        tmp_path / (name + ".onnx")
        for name in ("hey_jarvis_v0.1", "melspectrogram", "embedding_model")
    ]
    if files != "missing":
        wake.write_bytes(b"test")
        mel.write_bytes(b"test")
        if files != "partial":
            emb.write_bytes(b"" if files == "empty" else b"test")

    node = voice.VoiceCommandNode()
    assert node._muted
    if files == "complete":
        assert node._use_wakeword and node._state == "wake_listening"
        voice.OwwModel.assert_called_once_with(
            wakeword_models=[str(wake)],
            melspec_model_path=str(mel),
            embedding_model_path=str(emb),
            inference_framework="onnx",
        )
    else:
        assert not node._use_wakeword and node._state == "idle"
        assert node._oww_model is None
        assert any("VAD-Modus" in str(call) for call in node.log.warn.call_args_list)
        assert voice.OwwModel.call_count == int(files == "invalid")
