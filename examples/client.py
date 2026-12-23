"""Exercise a real MCP session locally. No AI service or credentials required."""

import argparse
import asyncio
import base64
import json
import os
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


async def run(engine, mode, output):
    params = StdioServerParameters(command=sys.executable, cwd=ROOT,
                                   args=["-m", "offstage", "--project", str(ROOT), "--godot", str(engine)])
    async with stdio_client(params) as (reader, writer), ClientSession(reader, writer) as client:
        await client.initialize()

        async def call(name, **args):
            response = await client.call_tool(name, args)
            if response.isError:
                raise RuntimeError(response.content[0].text)
            if name == "screenshot":
                return base64.b64decode(response.content[0].data)
            return json.loads(response.content[0].text)

        async def picture(name):
            output.mkdir(parents=True, exist_ok=True)
            file = output / f"{name}.png"
            file.write_bytes(await call("screenshot"))
            print(f"Saved {file}")

        try:
            state = await call("start_game", mode=mode)
            print(state["engine"], state["scene"])
            if mode != "headless":
                await picture("lab")
            before = await call("read_properties", path="Rover", names=["position"])
            await call("step", ticks=15, actions=["ui_right", "ui_accept"])
            after = await call("read_properties", path="Rover", names=["position"])
            lab = await call("read_properties", path=".", names=["activated", "ticks"])
            print("Before", before, "After", after, "Lab", lab)
            if lab["properties"] != {"activated": True, "ticks": 15}:
                raise RuntimeError("The beacon or tick count did not match")
            if after["properties"]["position"][0] <= before["properties"]["position"][0]:
                raise RuntimeError("The rover did not move")
            if mode != "headless":
                await call("step", ticks=12)
                await call("select_camera", path="DetailCamera")
                await picture("detail")
                await call("stop_game")
                studio = await call("start_game", mode=mode, model="res://demo/rover.tscn")
                player = studio["viewer"]["animation_players"][0]
                await call("seek_animation", path=player, clip="idle", seconds=0.5)
                await call("orbit_model", yaw=35, pitch=24, distance=1)
                await picture("studio")
        finally:
            await call("stop_game")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, default=os.getenv("GODOT_BIN"))
    parser.add_argument("--mode", choices=["headless", "private", "windowed"], default="headless")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts")
    options = parser.parse_args()
    if not options.godot:
        parser.error("set GODOT_BIN or use --godot")
    asyncio.run(run(options.godot.resolve(), options.mode, options.output))
