# Godot Offstage

**Let your AI agent play, test and see your Godot game without a window popping up on your screen.**

A Godot 4.8 add-on, a local MCP server and an agent skill. Works with Claude Code, Codex and other MCP clients. Windows and macOS. MIT licensed.

![Rover Lab in standby, captured by the MCP screenshot tool](docs/images/lab.png)

The agent can start the game, hold inputs for an exact number of physics ticks, read node properties, switch cameras, pose animated models and receive real rendered frames. The game takes no focus and no screen space while you keep working.

## Set it up with your AI agent

You need [Godot 4.8](https://godotengine.org/download/), [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git. Open your game project in your agent and send it this:

> Set up Godot Offstage in this project. Clone https://github.com/AlexeyPlatkovsky/godot-offstage outside the project, read its README.md and follow "Instructions for AI agents".

The agent copies the add-on and the skill, registers the MCP server, checks your save handling and shows you a frame from your game. Prefer to do it by hand? See [Setup](docs/setup.md).

## Instructions for AI agents

Follow these steps when a user asks you to set up Godot Offstage in their project. Run the commands from this checkout. Every step can be repeated safely.

1. **Find the paths.** You need the directory with the user's `project.godot` and the Godot 4.8 editor. On Windows use the regular .exe, not the console one. On macOS `Godot.app` is enough. Ask the user only if you cannot find them. Keep this checkout in a permanent place outside the game: the server runs from here and serves any number of projects.
2. **Ask the user to close the project in the Godot editor.** An open editor can overwrite `project.godot`.
3. **Install.** Pass `--client` for the client you run in, or repeat it for both. Without it the command prints an MCP entry for another client.

   ```sh
   uv sync --locked
   uv run --locked python -m offstage.install --project "PATH/TO/GAME" --godot "PATH/TO/GODOT" --client claude --client codex
   ```

   It copies `addons/godot_offstage`, adds one autoload and one plug-in to `project.godot`, copies [the skill](skills/godot-offstage/SKILL.md) to `.claude/skills` or `.agents/skills`, and adds the server to `.mcp.json` or `.codex/config.toml`. Other settings stay as they are. If it reports a conflict, show it to the user before you use `--upgrade`.
4. **Protect the saves before the first run.** Search the project for `user://`, `FileAccess`, `ConfigFile` and `ResourceSaver`. If it writes anything the player would miss, it has to honor `--save-dir`. Propose [this small change](docs/setup.md#save-data) and wait for the user's decision. Do not run the game until this is settled.
5. **Check.** This starts the game twice, headless and then out of sight, and saves a picture.

   ```sh
   uv run --locked python -m offstage.install --project "PATH/TO/GAME" --godot "PATH/TO/GODOT" --check
   ```

   Open the picture, make sure it shows the game, and show it to the user. A black frame can be a loading screen.
6. **Finish.** Tell the user what changed and ask them to restart the agent session, because MCP servers load at startup. `.mcp.json` and `.codex/config.toml` now contain paths of this computer, so mention that before anyone commits them. No hooks are needed.

In the next session follow the installed skill.

## Try the demo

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

## Try it with an agent

Copy the server entry from [Codex TOML](examples/codex.toml) or [MCP JSON](examples/mcp.json) into your client's configuration, correct the paths and ask it to perform the following task.

> Launch the lab in private mode, paused. Read the rover's position. Hold ui_right and ui_accept for 15 physics ticks, then advance 12 ticks with no input. Select DetailCamera. Show the screenshot and report how far the rover moved. Stop the game even if a check fails.

![DetailCamera after the rover moved and the beacon turned orange](docs/images/detail.png)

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

The server controls the game process it launches. It cannot attach to a running editor or edit arbitrary scripts. There is no HTTP listener. Normal play leaves the runtime callbacks disabled.

| Guide | Contents |
| --- | --- |
| [Setup](docs/setup.md) | Manual installation, paths, save handling, troubleshooting |
| [Skill](skills/godot-offstage/SKILL.md) | How an agent should use the tools |
| [Tool reference](docs/tools.md) | All 15 tools, arguments, results and examples |
| [Architecture](docs/architecture.md) | Message sequence, stepping, rendering and lifecycle |
| [Contributing](CONTRIBUTING.md) | Test matrix, screenshots and packaging |
| [Agent guide](AGENTS.md) | Instructions for coding agents and MCP users |

[MIT license](LICENSE) · [Security and privacy](SECURITY.md) · [Release notes](CHANGELOG.md)
