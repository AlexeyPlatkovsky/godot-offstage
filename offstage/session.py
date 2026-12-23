"""One local game per client. Commands are serialized and never executed by a shell."""

import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time

from PIL import Image

from .process import launch

VIEWER = "res://addons/godot_offstage/viewer.tscn"
MODES = ("headless", "private", "windowed")


class OffstageError(RuntimeError):
    pass


def resource(project: Path, name: str, model: bool = False) -> str:
    relative = name.removeprefix("res://")
    parts = relative.split("/")
    if not name.startswith("res://") or any(c in relative for c in "\\:\0\r\n"):
        raise ValueError("Use a res:// path inside the selected project")
    if any(p in ("", ".", "..") or p.endswith(".") or p.strip() != p for p in parts):
        raise ValueError("Invalid resource path")
    file = (project / relative).resolve()
    extensions = (".glb", ".gltf", ".tscn", ".scn") if model else (".tscn", ".scn")
    if not file.is_relative_to(project) or file.suffix.lower() not in extensions or not file.is_file():
        raise ValueError("Expected an existing project resource: " + ", ".join(extensions))
    return name


def editor_binary(path: Path) -> Path:
    """Accept Godot.app as well as the executable inside it."""
    path = path.resolve()
    return path / "Contents/MacOS/Godot" if path.suffix == ".app" and path.is_dir() else path


def patient(action, deadline: float):
    """Windows can briefly refuse access to a file that was just renamed."""
    while True:
        try:
            return action()
        except PermissionError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.002)


def verify_png(data: bytes) -> None:
    with Image.open(io.BytesIO(data)) as frame:
        if frame.format != "PNG" or frame.width * frame.height > 16_777_216:
            raise OffstageError("Expected a PNG up to 16 megapixels")
        frame.load()


class Session:
    def __init__(self, project: Path, godot: Path, timeout: float = 30):
        self.project = project.resolve()
        self.godot = editor_binary(godot)
        if not (self.project / "project.godot").is_file():
            raise ValueError("Expected project.godot in the project directory")
        if not self.godot.is_file():
            raise ValueError("Set GODOT_BIN to an installed Godot editor executable")
        if os.name == "nt" and (self.godot.suffix.lower() != ".exe" or
                                self.godot.name.lower().endswith("_console.exe")):
            raise ValueError("Use the regular Godot .exe, not the console wrapper")
        self.timeout = timeout
        self._lock = threading.RLock()
        self._process = self._temp = self.directory = None
        self._last = None
        self._hz = 60
        self._serial = 0

    def start(self, mode="headless", scene="", model="", paused=True):
        with self._lock:
            if self._process is not None:
                raise OffstageError("Stop the current game before starting another")
            if mode not in MODES or (scene and model):
                raise ValueError("Choose a valid mode and at most one of scene or model")
            if scene:
                resource(self.project, scene)
            if model:
                resource(self.project, model, True)
                resource(self.project, VIEWER)
            if not (self.project / "addons/godot_offstage/runtime.gd").is_file():
                raise OffstageError("Install and enable Godot Offstage in Project Settings > Plugins")
            self._serial = 0
            self._temp = tempfile.TemporaryDirectory(prefix="godot-offstage-")
            self.directory = Path(self._temp.name)
            try:
                (self.directory / "save").mkdir()
                (self.directory / "launch.json").write_text('{"protocol":1}', encoding="utf-8")
                cmd = [str(self.godot), "--path", str(self.project),
                       "--log-file", str(self.directory / "game.log"), "--audio-driver", "Dummy"]
                if mode == "headless":
                    cmd.extend(["--headless", "--fixed-fps", "60"])
                else:
                    cmd.extend(["--windowed", "--resolution", "1280x720", "--max-fps", "60"])
                if scene or model:
                    cmd.append(VIEWER if model else scene)
                cmd.extend(["--", "--offstage-session", str(self.directory),
                            "--save-dir", str(self.directory / "save")])
                if paused:
                    cmd.append("--offstage-paused")
                if model:
                    cmd.extend(["--offstage-model", model])
                self._process = launch(cmd, self.project, mode == "private")
                ready = self._receive("ready.json", self.timeout)
                if ready.get("protocol") != 1 or ready.get("headless") != (mode == "headless"):
                    raise OffstageError("Unexpected add-on version or display mode")
                if model and ready.get("viewer", {}).get("model_path") != model:
                    error = ready.get("viewer", {}).get("error", "Model failed to load")
                    raise OffstageError(f"{error} {self.logs(10)}")
                self._hz = max(1, ready.get("physics_hz", 60))
                self._last = (mode, scene, model, paused)
                return ready
            except BaseException:
                self._close()
                raise

    def restart(self):
        with self._lock:
            if self._last is None:
                raise OffstageError("Start a game first")
            self.stop()
            return self.start(*self._last)

    def logs(self, lines=40):
        with self._lock:
            if self.directory is None:
                raise OffstageError("No active session")
            file = self.directory / "game.log"
            if not file.exists():
                return ""
            with file.open("rb") as stream:
                stream.seek(max(0, file.stat().st_size - 65536))
                return "\n".join(stream.read().decode("utf-8", "replace").splitlines()[-max(1, min(lines, 200)):])

    def _receive(self, name, timeout):
        deadline = time.monotonic() + timeout
        path = self.directory / name
        while not path.is_file():
            code = self._process.poll()
            if code is not None:
                raise OffstageError(f"Godot exited with code {code}. {self.logs(10)}")
            if time.monotonic() >= deadline:
                raise OffstageError(f"Timeout waiting for {name}. Is the plugin enabled? {self.logs(10)}")
            time.sleep(0.008)
        if path.stat().st_size > 4 * 1024 * 1024:
            raise OffstageError("Reply exceeds 4 MiB")
        reply = json.loads(patient(lambda: path.read_text(encoding="utf-8"), deadline))
        patient(path.unlink, deadline)
        return reply

    def command(self, op, **args):
        with self._lock:
            if self._process is None:
                raise OffstageError("Start a game first")
            serial = self._serial + 1
            payload = json.dumps({"id": serial, "op": op, "args": args}, allow_nan=False)
            if len(payload) > 65536:
                raise ValueError("Command too large")
            try:
                self._serial = serial
                temp = self.directory / "request.tmp"
                temp.write_text(payload, encoding="utf-8")
                patient(lambda: temp.replace(self.directory / "request.json"), time.monotonic() + 2)
                deadline = 2 if op == "quit" else self.timeout
                if op == "step":
                    deadline += min(600, max(0, args["ticks"])) / self._hz
                reply = self._receive("reply.json", deadline)
                if reply.get("id") != serial or not isinstance(reply.get("result"), dict):
                    raise OffstageError("Mismatched command reply")
            except BaseException:
                # A timed-out input may already have run. Never replay it.
                self._close()
                raise
            result = reply["result"]
            if "error" in result:
                raise OffstageError(result["error"])
            return result

    def capture(self):
        with self._lock:
            result = self.command("capture")
            expected = f"frame_{self._serial}.png"
            if result.get("file") != expected:
                raise OffstageError("Unexpected screenshot name")
            path = self.directory / expected
            if path.is_symlink() or path.stat().st_size > 24 * 1024 * 1024:
                raise OffstageError("Invalid image file")
            data = path.read_bytes()
            path.unlink()
            verify_png(data)
            return data

    def _close(self):
        try:
            if self._process is not None:
                self._process.close()
        finally:
            self._process = None
            if self._temp is not None:
                self._temp.cleanup()
                self._temp = self.directory = None

    def stop(self):
        with self._lock:
            if self._process is None:
                return {"stopped": False}
            try:
                if self._process.poll() is None:
                    self.command("quit")
                code = self._process.wait(3)
                return {"stopped": True, "exit_code": code, "log_tail": self.logs(8)}
            except (OffstageError, subprocess.TimeoutExpired) as exc:
                return {"stopped": True, "warning": str(exc)}
            finally:
                self._close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.stop()
