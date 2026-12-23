"""Integration checks against the included lab. Set GODOT_BIN to the editor binary."""

import io
import os
from pathlib import Path
import sys
import unittest
from PIL import Image

from offstage.session import OffstageError, Session

ROOT = Path(__file__).resolve().parents[1]
ENGINE = os.getenv("GODOT_BIN")
ROVER = "res://demo/rover.tscn"


@unittest.skipUnless(ENGINE, "set GODOT_BIN for engine integration")
class EngineTests(unittest.TestCase):
    def setUp(self):
        self.game = Session(ROOT, Path(ENGINE))
        self.addCleanup(self.game.stop)

    def read(self, path, *names):
        return self.game.command("read", path=path, names=list(names))["properties"]

    def stop_clean(self):
        result = self.game.stop()
        self.assertEqual(result.get("exit_code"), 0, result)
        self.assertNotIn("ERROR:", result["log_tail"])

    def test_exact_ticks_input_and_release(self):
        status = self.game.start()
        self.assertTrue(status["paused"] and status["headless"])
        self.assertEqual(self.read(".", "ticks")["ticks"], 0)
        x = self.read("Rover", "position")["position"][0]
        self.game.command("step", ticks=12, actions=["ui_right", "ui_accept"])
        self.assertEqual(self.read(".", "ticks", "activated"), {"ticks": 12, "activated": True})
        moved = self.read("Rover", "position")["position"][0]
        self.assertGreater(moved, x)
        self.game.command("step", ticks=1, actions=[])
        self.assertEqual(self.read("Rover", "position")["position"][0], moved)
        self.assertEqual(self.read(".", "ticks")["ticks"], 13)
        self.assertNotIn("ERROR:", self.game.logs(200))
        self.stop_clean()

    def test_many_commands_in_a_row(self):
        # Windows refused a freshly renamed message about once in a thousand commands.
        self.game.start()
        for _ in range(1500):
            self.game.command("status")
        self.stop_clean()

    def test_validation_does_not_poison_session(self):
        self.game.start()
        with self.assertRaises(OffstageError):
            self.game.start()
        for op, args in [
            ("step", {"ticks": 1, "actions": ["ui_right", "not_an_action"]}),
            ("step", {"ticks": 0, "actions": []}),
            ("tree", {"path": "../GodotOffstage", "depth": 1}),
            ("read", {"path": ".", "names": ["script"]}),
            ("read", {"path": ".", "names": ["not_a_property"]}),
            ("camera", {"path": "Rover"}), ("capture", {}), ("unknown", {}),
        ]:
            with self.subTest(op=op), self.assertRaises(OffstageError):
                self.game.command(op, **args)
        self.game.command("step", ticks=2, actions=["ui_right"])
        self.assertEqual(self.read(".", "ticks")["ticks"], 2)
        self.stop_clean()

    def test_inspection_pause_restart_and_save_cleanup(self):
        self.game.start(scene="res://demo/main.tscn")
        folder = self.game.directory
        nodes = self.game.command("tree", path=".", depth=1)["nodes"]
        self.assertTrue(any(node["path"] == "Rover" for node in nodes))
        self.assertIn("ui_accept", self.game.command("actions")["actions"])
        self.assertTrue(self.game.command("camera", path="DetailCamera")["current"])
        self.assertEqual(self.game.command("speed", scale=2.0)["time_scale"], 2)
        self.assertFalse(self.game.command("pause", paused=False)["paused"])
        with self.assertRaisesRegex(OffstageError, "Pause"):
            self.game.command("step", ticks=2, actions=[])
        self.assertTrue(self.game.command("pause", paused=True)["paused"])
        self.assertEqual(self.game.restart()["time_scale"], 1)
        self.assertFalse(folder.exists())
        self.assertEqual(self.read(".", "ticks")["ticks"], 0)
        self.stop_clean()

    def test_model_inspection_and_animation(self):
        info = self.game.start(model=ROVER)["viewer"]
        self.assertEqual(info["model_path"], ROVER)
        self.assertTrue(all(value > 0 for value in info["bounds"]["size"]))
        player = info["animation_players"][0]
        node = self.game.command("tree", path=player, depth=0)["nodes"][0]
        self.assertIn("idle", node["clips"])
        self.game.command("seek", path=player, clip="idle", seconds=0.3)
        self.assertAlmostEqual(self.read(player, "current_animation_position")["current_animation_position"], 0.3, places=4)
        with self.assertRaises(OffstageError):
            self.game.command("seek", path=player, clip="idle", seconds=999)
        self.assertNotIn("ERROR:", self.game.logs(200))
        self.stop_clean()

    @unittest.skipUnless(sys.platform in ("win32", "darwin") and os.getenv("OFFSTAGE_GPU") == "1",
                         "set OFFSTAGE_GPU=1 on Windows or macOS")
    def test_private_frames(self):
        self.game.start("private")
        first = self.game.capture()
        with Image.open(io.BytesIO(first)) as frame:
            self.assertEqual(frame.size, (1280, 720))
            self.assertTrue(any(lo != hi for lo, hi in frame.getextrema()))
        self.game.command("camera", path="DetailCamera")
        self.assertNotEqual(first, self.game.capture())
        self.assertNotIn("ERROR:", self.game.logs(200))
        self.stop_clean()
        self.game.start("private", model=ROVER)
        studio = self.game.capture()
        self.game.command("orbit", yaw=-50, pitch=15, distance=1)
        self.assertNotEqual(studio, self.game.capture())
        self.assertNotIn("ERROR:", self.game.logs(200))
        self.stop_clean()
