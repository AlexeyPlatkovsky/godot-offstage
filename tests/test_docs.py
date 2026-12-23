"""Keep the repository examples, schemas, images and relative links in sync."""

import asyncio
import configparser
import json
from pathlib import Path
import re
import tomllib
import unittest

from PIL import Image

from offstage.server import build_server

ROOT = Path(__file__).resolve().parents[1]


class DocumentationTests(unittest.TestCase):
    def test_links_and_images(self):
        documents = [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md"), *(ROOT / "skills").rglob("*.md")]
        for doc in documents:
            text = doc.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)]+)\)", text):
                if link.startswith("https://"):
                    continue
                path = doc.parent / link.split("#")[0]
                self.assertTrue(path.is_file(), f"{doc.name} -> {link}")
                if path.suffix == ".png":
                    with Image.open(path) as frame:
                        self.assertEqual(frame.size, (1280, 720))
                        frame.verify()

    def test_examples_and_tool_names(self):
        config = json.loads((ROOT / "examples/mcp.json").read_text())
        codex = tomllib.loads((ROOT / "examples/codex.toml").read_text())
        self.assertEqual(config["mcpServers"]["godot_offstage"]["args"], codex["mcp_servers"]["godot_offstage"]["args"])
        tools = asyncio.run(build_server(None).list_tools())
        reference = (ROOT / "docs/tools.md").read_text(encoding="utf-8")
        for tool in tools:
            self.assertIn(f"| `{tool.name}` |", reference)
        skill = (ROOT / "skills/godot-offstage/SKILL.md").read_text(encoding="utf-8")
        used = set(re.findall(r"`([a-z]+_[a-z_]+)(?:\(|`)", skill)) - {"godot_offstage"}
        self.assertLessEqual(used, {tool.name for tool in tools})
        for example in re.findall(r"```json\n(.*?)\n```", reference, re.DOTALL):
            for call in json.loads(example):
                self.assertIn(call["name"], {tool.name for tool in tools})

    def test_versions_match_everywhere(self):
        config = configparser.ConfigParser()
        config.read(ROOT / "addons/godot_offstage/plugin.cfg")
        project = tomllib.loads((ROOT / "pyproject.toml").read_text())
        version = project["project"]["version"]
        self.assertEqual(json.loads(config["plugin"]["version"]), version)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^\*\*Version (\S+)\*\*", readme, re.MULTILINE), [version])
        self.assertIn(f"\n| {version.rpartition('.')[0]} |", readme)
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        releases = re.findall(r"^## \[(\d+\.\d+\.\d+)\] - \d{4}-\d\d-\d\d$", changelog, re.MULTILINE)
        self.assertEqual(releases[0], version)
        lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
        locked = [item["version"] for item in lock["package"] if item["name"] == "godot-offstage"]
        self.assertEqual(locked, [version])
