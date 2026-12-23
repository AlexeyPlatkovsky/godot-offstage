# Godot AI Bridge

**Run a Godot scene, advance it by physics ticks, and inspect the result from an MCP client.**

A Godot editor plug-in, a local Python server and a small playable robotics lab. MIT licensed.

![Rover Lab in standby, captured by the MCP screenshot tool](docs/images/lab.png)

The client can drive the rover, read its position, switch cameras, pose an animated model and receive the actual viewport as a PNG. All three images in this guide came from [the example MCP client](examples/client.py). The demo and tests need no AI subscription or API key.

## Quick start

Works on Windows and macOS with the standard Godot 4.8 stable editor. Use Python 3.11+ and [uv](https://docs.astral.sh/uv/getting-started/installation/). Install [Git LFS](https://git-lfs.com/) for the documentation images. Run the following from this checkout. Change the path to your regular editor.

Windows, in PowerShell:

```powershell
$env:GODOT_BIN = 'D:\godot\4.8-stable\Godot_v4.8-stable_win64.exe'
uv sync --locked
uv run --locked python examples/client.py
```

macOS, in a terminal:

```sh
export GODOT_BIN=/Applications/Godot.app
uv sync --locked
uv run --locked python examples/client.py
```

This launches a real MCP server and a headless copy of the demo. The client holds `ui_right` and `ui_accept` for 15 ticks and checks that the rover moved right and the beacon switched on. Expect `ticks = 15`, `activated = true` and an X position near `0.6625`.

To capture the game and model without a window on your screen, run the same example with graphics enabled.

```sh
uv run --locked python examples/client.py --mode private
```

Open `artifacts/lab.png`, `artifacts/detail.png` and `artifacts/studio.png`. To play directly, open `project.godot` in Godot and press F5. Use the arrow keys to drive, Enter to toggle the beacon and C to switch cameras.

| Launch mode | Window | What to test |
| --- | --- | --- |
| `headless` (default) | None | Scene state, physics, input and animation data |
| `private` | Out of sight | GPU rendering and screenshots without taking focus |
| `windowed` | Visible on your desktop | Interactive debugging and captures |

Private mode still uses the GPU and needs a logged-in desktop session. On Windows the game opens on a separate desktop. On macOS it uses the engine's own embedded mode, the one that places a running game inside the editor, and has no window at all. [How it works](docs/architecture.md#private-mode). It never retries with a visible window. Linux has headless and windowed modes only, and its live game tests have not been run.

## Use with an agent

1. Start with the included lab. Run `uv sync --locked` once in this repository.
2. Copy the server entry from [Codex TOML](examples/codex.toml) or [MCP JSON](examples/mcp.json) into your client's configuration. Update the checkout, Godot and project paths. [Setup details](docs/setup.md) explain all three.
3. Enable the server in the client and ask it to perform the following task.

> Launch the lab in private mode, paused. Read the rover's position. Hold ui_right and ui_accept for 15 physics ticks, then advance 12 ticks with no input. Select DetailCamera. Show the screenshot and report how far the rover moved. Stop the game even if a check fails.

![DetailCamera after the rover moved and the beacon turned orange](docs/images/detail.png)

## Install in another project

Build the add-on archive, extract it at the root of a trusted Godot project and enable **Godot AI Bridge** under **Project → Project Settings → Plugins**. Leave the Python server in this checkout. Change only the `--project` argument when switching targets.

```powershell
uv run --locked python tools/package.py
```

**Check your save handling before launching another game.** The bridge passes `--save-dir` to the project. Godot does not automatically redirect `user://`. A project that ignores this argument may read or write real saves. [See the save adapter and trust boundary](docs/setup.md#save-data).

## Inspect a model

Launch with `model="res://demo/rover.tscn"` and `mode="private"`. Read `viewer.animation_players`, seek `idle` at 0.5 seconds, orbit the camera and call `screenshot`. Imported GLB and glTF models work through Godot's scene importer.

![The model studio showing the rover at half a second into its idle clip](docs/images/studio.png)

## How it fits together

```mermaid
flowchart LR
    Client["MCP client"] <-->|stdio| Server["Python server"]
    Server -->|launch and stop| Game["Godot editor binary"]
    Server <-->|per-session JSON and PNG| Runtime["Runtime autoload"]
    Game --> Runtime
    Runtime --> Scene["Game scene"]
    Runtime --> Viewer["Model studio"]
```

The bridge controls the game process it launches. It cannot attach to a running editor or edit arbitrary scripts. There is no HTTP listener. Normal play leaves the runtime callbacks disabled.

| Guide | Contents |
| --- | --- |
| [Setup](docs/setup.md) | Installation, paths, save handling, troubleshooting |
| [Tool reference](docs/tools.md) | All 15 tools, arguments, results and examples |
| [Architecture](docs/architecture.md) | Message sequence, stepping, rendering and lifecycle |
| [Contributing](CONTRIBUTING.md) | Test matrix, screenshots and packaging |
| [Agent guide](AGENTS.md) | Instructions for coding agents and MCP users |

[MIT license](LICENSE) · [Security and privacy](SECURITY.md) · [Release notes](CHANGELOG.md)
