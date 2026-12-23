"""The installer for coding agents: repeatable, careful with existing files, and it really runs."""

import json
import os
from pathlib import Path
import sys
import tempfile
import time
import tomllib
import unittest

from PIL import Image

from offstage.install import ADDON, AUTOLOAD, PLUGIN, InstallError, check, enable, install, written_saves
from offstage.session import editor_binary

ENGINE = os.getenv("GODOT_BIN")
PROJECT = """; A comment stays.
config_version=5

[application]

config/name="Game [beta]"
run/main_scene="res://main.tscn"

[autoload]

Data="*res://data.gd"

[editor_plugins]

enabled=PackedStringArray("res://addons/other/plugin.cfg")

[rendering]

anti_aliasing/quality/msaa_3d=2
"""


class SetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="offstage setup ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.config = self.root / "project.godot"
        self.config.write_bytes(PROJECT.encode())
        self.godot = Path(sys.executable).resolve()

    def files(self):
        return {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_existing_settings_survive(self):
        text = enable(PROJECT)
        self.assertIn(f'Data="*res://data.gd"\nGodotOffstage="{AUTOLOAD}"\n\n[editor_plugins]', text)
        self.assertIn(f'enabled=PackedStringArray("res://addons/other/plugin.cfg", "{PLUGIN}")', text)
        left = text.replace(f'GodotOffstage="{AUTOLOAD}"\n', "").replace(f', "{PLUGIN}"', "")
        self.assertEqual(left, PROJECT)
        self.assertEqual(enable(text), text)

    def test_missing_and_empty_sections(self):
        for text in ("config_version=5\n", "config_version=5\n\n[autoload]\n\n[editor_plugins]\n\nenabled=PackedStringArray()\n"):
            result = enable(text)
            self.assertEqual(result.count("[autoload]"), 1)
            self.assertEqual(result.count("[editor_plugins]"), 1)
            self.assertIn(f'enabled=PackedStringArray("{PLUGIN}")', result)
            self.assertLess(result.index("[autoload]"), result.index("GodotOffstage="))
            self.assertEqual(enable(result), result)

    def test_install_twice_changes_nothing(self):
        self.config.write_bytes(PROJECT.replace("\n", "\r\n").encode())
        install(self.root, self.godot, ["claude", "codex"])
        first = self.files()
        self.assertNotIn(b"\n", first["project.godot"].replace(b"\r\n", b""))
        install(self.root, self.godot, ["claude", "codex"])
        self.assertEqual(self.files(), first)
        claude = json.loads((self.root / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["godot_offstage"]
        codex = tomllib.loads((self.root / ".codex/config.toml").read_text(encoding="utf-8"))["mcp_servers"]["godot_offstage"]
        self.assertEqual(claude["args"], codex["args"])
        self.assertEqual(claude["args"][-1], self.root.as_posix())
        for folder in (".claude", ".agents"):
            self.assertTrue((self.root / folder / "skills/godot-offstage/SKILL.md").is_file())

    def test_other_client_settings_survive(self):
        (self.root / ".mcp.json").write_text('{"mcpServers":{"mine":{"command":"x"}},"note":"тест"}', encoding="utf-8")
        (self.root / ".codex").mkdir()
        (self.root / ".codex/config.toml").write_text('# keep\nmodel = "m"\n', encoding="utf-8")
        install(self.root, self.godot, ["claude", "codex"])
        config = json.loads((self.root / ".mcp.json").read_text(encoding="utf-8"))
        self.assertEqual(config["mcpServers"]["mine"], {"command": "x"})
        self.assertEqual(config["note"], "тест")
        self.assertTrue((self.root / ".codex/config.toml").read_text(encoding="utf-8").startswith('# keep\nmodel = "m"\n'))

    def test_local_changes_need_upgrade(self):
        install(self.root, self.godot, [])
        script = self.root / ADDON / "viewer.gd"
        original = script.read_bytes()
        script.write_text("# mine", encoding="utf-8")
        with self.assertRaisesRegex(InstallError, "viewer.gd"):
            install(self.root, self.godot, [])
        self.assertEqual(script.read_text(encoding="utf-8"), "# mine")
        install(self.root, self.godot, [], upgrade=True)
        self.assertEqual(script.read_bytes(), original)

    def test_edited_skill_and_entry_are_kept(self):
        install(self.root, self.godot, ["claude"])
        skill = self.root / ".claude/skills/godot-offstage/SKILL.md"
        skill.write_text("mine", encoding="utf-8")
        with self.assertRaisesRegex(InstallError, "SKILL.md"):
            install(self.root, self.godot, ["claude"])
        self.assertEqual(skill.read_text(encoding="utf-8"), "mine")
        install(self.root, self.godot, ["claude"], upgrade=True)
        file = self.root / ".mcp.json"
        file.write_text('{"mcpServers":{"godot_offstage":{"command":"old"}}}', encoding="utf-8")
        with self.assertRaisesRegex(InstallError, "different godot_offstage entry"):
            install(self.root, self.godot, ["claude"])
        self.assertIn('"old"', file.read_text(encoding="utf-8"))

    def test_real_saves_are_told_from_engine_files(self):
        now = time.time()
        for name, age in (("slot/save.json", 0), ("old.json", 500), ("logs/godot.log", 0), ("vulkan/a.cache", 0)):
            file = self.root / "user" / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.touch()
            os.utime(file, (now - age, now - age))
        self.assertEqual(written_saves(self.root / "user", now), ["slot/save.json"])
        self.assertEqual(written_saves(self.root / "missing", now), [])

    def test_conflicts_stop_before_any_write(self):
        self.config.write_text('[autoload]\n\nGodotOffstage="*res://mine.gd"\n', encoding="utf-8")
        before = self.files()
        with self.assertRaises(InstallError):
            install(self.root, self.godot, ["claude"])
        with self.assertRaises(InstallError):
            install(self.root / "nowhere", self.godot, [])
        self.assertEqual(self.files(), before)

    @unittest.skipUnless(ENGINE, "set GODOT_BIN to run an installed project")
    def test_installed_project_runs(self):
        self.config.write_text('config_version=5\n[application]\nconfig/name="Offstage setup test"\nrun/main_scene="res://main.tscn"\n',
                               encoding="utf-8")
        (self.root / "main.tscn").write_text('[gd_scene format=3]\n[node name="Main" type="Node2D"]\n', encoding="utf-8")
        godot = editor_binary(Path(ENGINE))
        install(self.root, godot, ["claude"])
        if os.getenv("OFFSTAGE_GPU") != "1":
            self.skipTest("set OFFSTAGE_GPU=1 for the picture")
        report, problems = check(self.root, godot, self.root / "out")
        self.assertTrue(report[0].startswith("headless: res://main.tscn"), report)
        self.assertEqual(problems, [])
        if sys.platform in ("win32", "darwin"):
            with Image.open(self.root / "out/offstage-check.png") as frame:
                frame.verify()
