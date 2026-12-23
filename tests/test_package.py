"""Exercise the distributable archive in a separate project."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from zipfile import ZipFile

from offstage.session import Session, editor_binary
from tools.package import build

ENGINE = os.getenv("GODOT_BIN")


class ArchiveTests(unittest.TestCase):
    def test_reproducible_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            first = build(out).read_bytes()
            self.assertEqual(first, build(out).read_bytes())
            with ZipFile(build(out)) as archive:
                paths = archive.namelist()
                self.assertTrue(all(p.startswith("addons/godot_offstage/") for p in paths))
                for file in ("plugin.cfg", "plugin.gd", "runtime.gd", "inspect.gd", "viewer.tscn", "LICENSE"):
                    self.assertIn("addons/godot_offstage/" + file, paths)
                self.assertNotIn(b"res://demo", b"".join(archive.read(p) for p in paths))

    @unittest.skipUnless(ENGINE, "set GODOT_BIN to run a separate project")
    def test_project_without_demo(self):
        with tempfile.TemporaryDirectory(prefix="offstage isolated ") as directory:
            root = Path(directory).resolve()
            with ZipFile(build(root)) as archive:
                archive.extractall(root)
            (root / "project.godot").write_text(
                'config_version=5\n[application]\nconfig/name="Offstage test"\n'
                'run/main_scene="res://outside.tscn"\n[autoload]\n'
                'GodotOffstage="*res://addons/godot_offstage/runtime.gd"\n', encoding="utf-8")
            (root / "outside.tscn").write_text(
                '[gd_scene format=3]\n[node name="Outside" type="Node2D"]\n'
                '[node name="Lens" type="Camera2D" parent="."]\n'
                '[node name="Ball" type="RigidBody3D" parent="."]\n', encoding="utf-8")
            ordinary = subprocess.run([editor_binary(Path(ENGINE)), "--headless", "--path", str(root), "--quit-after", "5",
                                       "--", "--save-dir", str(root / "save")],
                                      cwd=root, timeout=15, capture_output=True)
            self.assertEqual(ordinary.returncode, 0)
            self.assertFalse((root / "ready.json").exists())
            with Session(root, Path(ENGINE)) as session:
                self.assertEqual(session.start()["scene"], "res://outside.tscn")
                self.assertTrue(session.command("camera", path="Lens")["current"])
                y = 0
                for _ in range(3):
                    session.command("step", ticks=1, actions=[])
                    props = session.command("read", path="Ball", names=["position"])["properties"]
                    self.assertLess(props["position"][1], y)
                    y = props["position"][1]
                self.assertNotIn("ERROR:", session.logs())
