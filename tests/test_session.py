"""Validation tests independent of Godot and a graphics device."""

import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from offstage.session import OffstageError, Session, resource, verify_png


class SessionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="offstage project ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.exe = self.root / "engine.exe"
        for name in ("engine.exe", "project.godot", "addons/godot_offstage/runtime.gd", "a b.tscn", "part.glb"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        self.game = Session(self.root, self.exe, timeout=0.04)

    def test_project_path_with_spaces(self):
        self.assertEqual(resource(self.root, "res://a b.tscn"), "res://a b.tscn")
        self.assertEqual(resource(self.root, "res://part.glb", True), "res://part.glb")

    def test_invalid_paths(self):
        for path in ["user://a.tscn", "res://../a.tscn", "res://./a b.tscn", "res:////a.tscn",
                     "res://c:/a.tscn", "res://a\\b.tscn", "res://project.godot", "res://missing.tscn",
                     "res://part.glb", "res://a b.tscn\x00", "res://a b.tscn:secret"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                resource(self.root, path)

    def test_inactive_session(self):
        self.assertFalse(self.game.stop()["stopped"])
        for call in [self.game.restart, self.game.capture, self.game.logs]:
            with self.assertRaises(OffstageError):
                call()

    @patch("offstage.session.launch")
    def test_reject_before_launch(self, launch):
        with self.assertRaises(ValueError):
            self.game.start("invalid")
        with self.assertRaises(ValueError):
            self.game.start(scene="res://a b.tscn", model="res://part.glb")
        launch.assert_not_called()

    @patch("offstage.session.launch")
    def test_timeout_stops_game_and_removes_files(self, launch):
        launch.return_value.poll.return_value = None
        with self.assertRaisesRegex(OffstageError, "Timeout"):
            self.game.start()
        cmd, cwd, private = launch.call_args.args
        self.assertEqual(cwd, self.root)
        self.assertFalse(private)
        self.assertIn("--headless", cmd)
        self.assertIn("--offstage-paused", cmd)
        save = Path(cmd[cmd.index("--save-dir") + 1])
        self.assertFalse(save.parent.exists())
        launch.return_value.close.assert_called_once()

    @patch("offstage.session.launch")
    def test_child_exit_includes_log(self, launch):
        def exit_code():
            (self.game.directory / "game.log").write_text("startup failed", encoding="utf-8")
            return 42
        launch.return_value.poll.side_effect = exit_code
        with self.assertRaisesRegex(OffstageError, "42.*startup failed"):
            self.game.start()

    @patch("offstage.session.launch")
    def test_mismatched_reply_is_fatal(self, launch):
        def simulate():
            directory = self.game.directory
            if (directory / "request.json").exists():
                (directory / "reply.json").write_text('{"id":99,"result":{}}')
            else:
                (directory / "ready.json").write_text(json.dumps({"protocol": 1, "headless": True}))
        launch.return_value.poll.side_effect = simulate
        self.game.timeout = 1
        self.game.start()
        with self.assertRaisesRegex(OffstageError, "Mismatched"):
            self.game.command("status")
        launch.return_value.close.assert_called_once()
        self.assertIsNone(self.game.directory)

    def test_locked_reply_is_read_again(self):
        self.game.directory = self.root
        reply = self.root / "reply.json"
        reply.write_text('{"id":1}', encoding="utf-8")
        self.game.timeout = 1
        with patch.object(Path, "read_text", side_effect=[PermissionError, '{"id":1}']):
            self.assertEqual(self.game._receive("reply.json", 1), {"id": 1})
        self.assertFalse(reply.exists())
        with patch.object(Path, "read_text", side_effect=PermissionError), self.assertRaises(PermissionError):
            reply.touch()
            self.game._receive("reply.json", 0.02)

    def test_frame_validation(self):
        image = Image.new("RGB", (10, 10))
        def encode(fmt):
            buf = io.BytesIO()
            image.save(buf, fmt)
            return buf.getvalue()
        verify_png(encode("PNG"))  # A fade to black is a legitimate game frame.
        image.putpixel((1, 1), (20, 90, 100))
        verify_png(encode("PNG"))
        with self.assertRaises(OffstageError):
            verify_png(encode("BMP"))
        with self.assertRaises(OSError):
            verify_png(b"not an image")
