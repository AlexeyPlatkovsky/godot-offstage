"""Import a real binary glTF, toggle the plug-in via the editor, and inspect the mesh."""

import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from zipfile import ZipFile

from offstage.install import closing_crash
from offstage.session import Session, editor_binary
from tools.package import build

ENGINE = os.getenv("GODOT_BIN")
PROBE = """@tool
extends EditorPlugin

func _enter_tree():
    probe.call_deferred()

func probe():
    await get_tree().process_frame
    EditorInterface.set_plugin_enabled("godot_offstage", true)
    print("ADDED ", ProjectSettings.get_setting("autoload/GodotOffstage"))
    EditorInterface.set_plugin_enabled("godot_offstage", false)
    print("REMOVED ", not ProjectSettings.has_setting("autoload/GodotOffstage"))
    EditorInterface.set_plugin_enabled("godot_offstage", true)
    ProjectSettings.save()
"""


def triangle():
    vertices = struct.pack("<9f", 0, 0, 0, 2, 0, 0, 0, 1, 0)
    data = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0}], "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
            "buffers": [{"byteLength": len(vertices)}],
            "bufferViews": [{"buffer": 0, "byteLength": len(vertices), "target": 34962}],
            "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3,
                           "type": "VEC3", "min": [0, 0, 0], "max": [2, 1, 0]}]}
    raw = json.dumps(data).encode()
    raw += b" " * (-len(raw) % 4)
    chunks = struct.pack("<I4s", len(raw), b"JSON") + raw + struct.pack("<I4s", len(vertices), b"BIN\0") + vertices
    return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


@unittest.skipUnless(ENGINE, "set GODOT_BIN to exercise editor installation")
class PluginInstallTests(unittest.TestCase):
    def test_enable_disable_and_glb(self):
        with tempfile.TemporaryDirectory(prefix="offstage import ") as tmp:
            root = Path(tmp)
            with ZipFile(build(root)) as archive:
                archive.extractall(root)
            config = root / "project.godot"
            config.write_text('config_version=5\n[application]\nconfig/name="Offstage test"\n')
            (root / "sample.glb").write_bytes(triangle())
            probe = root / "addons/probe"
            probe.mkdir()
            (probe / "plugin.cfg").write_text(
                '[plugin]\nname="Probe"\ndescription="Probe"\nauthor="Tests"\nversion="1"\nscript="probe.gd"\n')
            (probe / "probe.gd").write_text(PROBE, encoding="utf-8")

            def editor(*flags):
                log = root / "probe.log"
                cmd = [editor_binary(Path(ENGINE)), "--headless", "--path", str(root), "--log-file", str(log),
                       *flags, "--", "--save-dir", str(root / "save")]
                run = subprocess.run(cmd, cwd=root, timeout=60, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                text = log.read_text(encoding="utf-8")
                # The log file does not contain the crash. Only the console output does.
                if "--import" not in flags or not closing_crash(run.stdout.decode("utf-8", "replace")):
                    self.assertEqual(run.returncode, 0, text)
                self.assertNotIn("ERROR:", text, text)
                return text

            editor("--import")
            with config.open("a") as stream:
                stream.write('\n[editor_plugins]\nenabled=PackedStringArray("res://addons/probe/plugin.cfg")\n')
            text = editor("--editor", "--quit-after", "45")
            self.assertIn("ADDED *res://addons/godot_offstage/runtime.gd", text)
            self.assertIn("REMOVED true", text)
            with Session(root, Path(ENGINE)) as session:
                studio = session.start(model="res://sample.glb")["viewer"]
                # Godot expands a flat mesh by a small epsilon on the zero-size axis.
                for actual, expected in zip(studio["bounds"]["size"], (2, 1, 0), strict=True):
                    self.assertAlmostEqual(actual, expected, delta=0.0001)
                self.assertNotIn("ERROR:", session.logs())
