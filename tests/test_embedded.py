"""The stand-in editor for private mode on macOS, with a fake game and then with the real one."""

from importlib.util import find_spec
import io
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

from offstage.embedded import DISPLAY, EditorLink, packet
from offstage.session import Session, editor_binary

ROOT = Path(__file__).resolve().parents[1]
ENGINE = os.getenv("GODOT_BIN")
GPU = sys.platform == "darwin" and ENGINE and os.getenv("OFFSTAGE_GPU") == "1"
BROKEN = """extends Node
var ticks := 0
func _ready() -> void:
	var nothing: Variant = null
	nothing.fail()
func _physics_process(_delta: float) -> void:
	ticks += 1
"""


class EditorLinkTests(unittest.TestCase):
    def test_packet_matches_var_to_bytes(self):
        # var_to_bytes(["ab:cde", 1, [PackedByteArray([1, 2, 3])]]) in Godot 4.8, after the length prefix.
        body = ("1c00000003000000" "0400000006000000" "61623a6364650000" "0200000001000000"
                "1c00000001000000" "1d00000003000000" "01020300")
        self.assertEqual(packet("ab:cde", b"\1\2\3").hex(), "34000000" + body)

    def test_app_bundle_resolves_to_executable(self):
        with tempfile.TemporaryDirectory() as folder:
            app = Path(folder).resolve() / "Godot.app"
            app.mkdir()
            self.assertEqual(editor_binary(app), app / "Contents/MacOS/Godot")
            self.assertEqual(editor_binary(app / "Contents/MacOS/Godot"), app / "Contents/MacOS/Godot")

    @unittest.skipIf(sys.platform == "win32", "Unix sockets")
    def test_link_greets_drains_and_cleans_up(self):
        link = EditorLink()
        self.addCleanup(link.close)
        folder = Path(link.path).parent
        self.assertLess(len(link.path), 104)
        self.assertEqual(folder.stat().st_mode & 0o777, 0o700)
        with socket.socket(socket.AF_UNIX) as game:
            game.settimeout(5)
            game.connect(link.path)
            self.assertEqual(game.recv(len(DISPLAY), socket.MSG_WAITALL), DISPLAY)
            game.sendall(bytes(4 * 1024 * 1024))  # Far more than a socket buffer holds.
        link.close()
        self.assertFalse(link.thread.is_alive())
        self.assertFalse(folder.exists())


@unittest.skipUnless(GPU, "set GODOT_BIN and OFFSTAGE_GPU=1 on macOS")
class PrivateMacTests(unittest.TestCase):
    def windows(self, session):
        import Quartz
        listed = Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionAll, Quartz.kCGNullWindowID)
        return [w for w in listed if w["kCGWindowOwnerPID"] == session._process.child.pid]

    def front(self):
        # lsappinfo asks the window server. NSWorkspace needs a run loop to notice a change.
        return subprocess.run(["lsappinfo", "front"], capture_output=True, text=True, check=True).stdout

    def setUp(self):
        self.session = Session(ROOT, Path(ENGINE))
        self.addCleanup(self.session.stop)

    @unittest.skipUnless(find_spec("Quartz"), "run with --with pyobjc-framework-Quartz")
    def test_private_game_has_no_window_and_no_focus(self):
        before = self.front()
        self.session.start("private")
        self.session.capture()
        self.assertEqual(self.windows(self.session), [])
        self.assertEqual(self.front(), before)

    @unittest.skipUnless(find_spec("Quartz"), "run with --with pyobjc-framework-Quartz")
    def test_window_probe_notices_an_ordinary_game(self):
        # Without this the check above could pass by seeing nothing at all. It opens a visible window.
        self.session.start("windowed")
        self.assertTrue(self.windows(self.session))

    def test_script_error_and_disabled_hidpi(self):
        with tempfile.TemporaryDirectory(prefix="offstage broken ") as folder:
            root = Path(folder).resolve()
            shutil.copytree(ROOT / "addons", root / "addons")
            (root / "project.godot").write_text(
                'config_version=5\n[application]\nconfig/name="Offstage broken test"\nrun/main_scene="res://main.tscn"\n'
                '[autoload]\nGodotOffstage="*res://addons/godot_offstage/runtime.gd"\n'
                '[display]\nwindow/dpi/allow_hidpi=false\n', encoding="utf-8")
            (root / "main.gd").write_text(BROKEN, encoding="utf-8")
            (root / "main.tscn").write_text(
                '[gd_scene format=3]\n[ext_resource type="Script" path="res://main.gd" id="1"]\n'
                '[node name="Main" type="Node"]\nscript = ExtResource("1")\n', encoding="utf-8")
            with Session(root, Path(ENGINE)) as session:
                session.start("private")
                session.command("step", ticks=3, actions=[])
                self.assertEqual(session.command("read", path=".", names=["ticks"])["properties"]["ticks"], 3)
                self.assertIn("SCRIPT ERROR", session.logs(200))
                with Image.open(io.BytesIO(session.capture())) as frame:
                    self.assertEqual(frame.size, (1280, 720))
