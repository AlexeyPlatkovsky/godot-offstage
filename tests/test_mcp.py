"""Test the transport boundary with the official MCP client, without an LLM."""

import asyncio
import base64
import json
import os
from pathlib import Path
import sys
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from offstage.session import verify_png

ROOT = Path(__file__).resolve().parents[1]
ENGINE = os.getenv("GODOT_BIN")
TOOLS = {"start_game", "stop_game", "restart_game", "status", "scene_tree", "read_properties",
         "input_actions", "pause_game", "step", "set_speed", "select_camera", "orbit_model",
         "seek_animation", "screenshot", "game_log"}


class ProtocolTests(unittest.TestCase):
    def test_tools_and_validation(self):
        asyncio.run(self.exercise(False))

    @unittest.skipUnless(ENGINE, "set GODOT_BIN for live MCP")
    def test_session_over_stdio(self):
        asyncio.run(self.exercise(True))

    async def exercise(self, live):
        executable = ENGINE if live else sys.executable
        server = StdioServerParameters(command=sys.executable, cwd=ROOT,
                                       args=["-m", "offstage", "--godot", executable, "--project", str(ROOT)])
        async with stdio_client(server) as (reader, writer), ClientSession(reader, writer) as client:
            await client.initialize()
            self.assertEqual({tool.name for tool in (await client.list_tools()).tools}, TOOLS)
            for method, values in [("start_game", {"mode": "invalid"}), ("step", {"ticks": 0}),
                                   ("set_speed", {"scale": 50}), ("status", {})]:
                self.assertTrue((await client.call_tool(method, values)).isError)
            if not live:
                return

            async def call(name, **kwargs):
                result = await client.call_tool(name, kwargs)
                self.assertFalse(result.isError, result.content)
                if name == "screenshot":
                    self.assertEqual(result.content[0].mimeType, "image/png")
                    return base64.b64decode(result.content[0].data)
                if name == "game_log":
                    return result.content[0].text
                return json.loads(result.content[0].text)

            state = await call("start_game")
            self.assertTrue(state["paused"])
            self.assertEqual((await call("scene_tree", depth=0))["nodes"][0]["name"], "Lab")
            self.assertIn("ui_right", (await call("input_actions"))["actions"])
            await call("step", ticks=4, actions=["ui_right"])
            result = await call("read_properties", path=".", names=["ticks"])
            self.assertEqual(result["properties"]["ticks"], 4)
            self.assertTrue((await client.call_tool("screenshot", {})).isError)
            self.assertTrue((await call("status"))["headless"])
            await call("pause_game", paused=False)
            await call("set_speed", scale=1.5)
            await call("restart_game")
            await call("select_camera", path="DetailCamera")
            self.assertNotIn("ERROR:", await call("game_log"))
            self.assertEqual((await call("stop_game"))["exit_code"], 0)
            gpu = sys.platform in ("win32", "darwin") and os.getenv("OFFSTAGE_GPU") == "1"
            await call("start_game", model="res://demo/rover.tscn", mode="private" if gpu else "headless")
            await call("orbit_model", yaw=-30, pitch=25)
            await call("seek_animation", path="Model/AnimationPlayer", clip="idle", seconds=0.3)
            if gpu:
                verify_png(await call("screenshot"))
            self.assertEqual((await call("stop_game"))["exit_code"], 0)
