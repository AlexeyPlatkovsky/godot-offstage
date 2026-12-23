# MCP tool reference

The transport uses the [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk). The client discovers schemas with `tools/list`. Call tools by name using a JSON object for the arguments. Unless noted, results are JSON objects. Errors use the MCP tool error channel.

## Session lifecycle

| Tool | Arguments | Result |
| --- | --- | --- |
| `start_game` | `mode` defaults to `headless`. Also accepts `private` or `windowed`. Optional `scene` or `model` and `paused` (default true). | Launch status. A model adds `viewer` with bounds and animation player paths. |
| `status` | None | Protocol, engine, current scene, headless flag, user data directory, pause, time scale, physics rate, FPS, node count and static memory bytes. |
| `restart_game` | None | Starts a fresh session with the last successful launch arguments. |
| `stop_game` | None | `stopped`, exit code and log tail on a normal exit. Safe to call again. |
| `game_log` | `lines` from 1 to 200, default 40 | Text from the end of the current session log, limited to 64 KiB. |

One MCP server owns one game. Use the default main scene by omitting both paths. `scene` accepts `.tscn` and `.scn`. `model` additionally accepts imported `.glb` and `.gltf`. Supply a project path such as `res://demo/rover.tscn`. Absolute filesystem paths and parent traversal are rejected.

## Observe and control

| Tool | Arguments | Behavior |
| --- | --- | --- |
| `scene_tree` | `path` defaults to `.`. `depth` 0–12, default 3 | Breadth-first nodes, types, paths, child counts, camera state and clip names. A 256-node limit sets `truncated`. |
| `read_properties` | `path`, `names` (1–32 strings) | A `properties` map of readable scalar, vector, color, rectangle or node path fields. Vectors become arrays. Strings are capped at 4,096 characters. |
| `input_actions` | None | Names from the project's InputMap. |
| `pause_game` | `paused` defaults to true | Sets the scene tree pause flag and returns status. |
| `step` | `ticks` 1–600, default 1. Optional `actions` with up to 16 names | Holds actions, advances physics, releases actions and pauses again. Requires a paused tree. |
| `set_speed` | `scale` 0.05–8 | Sets `Engine.time_scale` for this process and returns status. |
| `select_camera` | `path` | Makes a Camera3D or enabled Camera2D current in its own viewport. |
| `screenshot` | None | A PNG in an MCP image block from the main viewport. Requires graphics. |
| `orbit_model` | `yaw` defaults to 35°, `pitch` −89° to 89° defaults to 24°, `distance` 0.1–10 defaults to 1 | Reframes the studio camera around the initial model bounds. The camera stops before clipping the bounds. |
| `seek_animation` | `path`, `clip`, `seconds` from 0 to the clip duration | Samples an AnimationPlayer pose and pauses playback. Returns the clip, time and length. |

Node paths are relative to the current scene. `.` means the root. Use plain child names such as `Rover/AnimationPlayer`. Autoloads, parent traversal and property subpaths are outside the supported view. A subviewport camera changes the main image only if the scene displays that subviewport.

## Example calls

Each row below is a separate MCP call. With the lab paused, a 15-tick drive moves the rover about 0.6625 units along X.

```json
[
  {"name":"start_game","arguments":{"mode":"headless"}},
  {"name":"scene_tree","arguments":{"depth":1}},
  {"name":"read_properties","arguments":{"path":"Rover","names":["position"]}},
  {"name":"step","arguments":{"ticks":15,"actions":["ui_right","ui_accept"]}},
  {"name":"read_properties","arguments":{"path":".","names":["ticks","activated"]}},
  {"name":"stop_game","arguments":{}}
]
```

The expected second property response is `{"properties":{"activated":true,"ticks":15}}`. A client must inspect results and stop on an unexpected value. For a complete implementation, see [client.py](../examples/client.py).

Use a separate session for the studio.

```json
[
  {"name":"start_game","arguments":{"mode":"private","model":"res://demo/rover.tscn"}},
  {"name":"scene_tree","arguments":{"path":"Model/AnimationPlayer","depth":0}},
  {"name":"seek_animation","arguments":{"path":"Model/AnimationPlayer","clip":"idle","seconds":0.5}},
  {"name":"orbit_model","arguments":{"yaw":35,"pitch":24,"distance":1}},
  {"name":"screenshot","arguments":{}},
  {"name":"stop_game","arguments":{}}
]
```

## Timing and input

- `step` counts physics updates. It does not count render frames. UI tweens, real-time clocks and nodes that run while paused can advance independently. If game code pauses itself, inspect state before issuing another command.
- Held actions use [Godot Input.action_press](https://docs.godotengine.org/en/stable/classes/class_input.html#class-input-method-action-press). Polling works with `is_action_pressed` and `get_axis`. Code relying solely on raw events, mouse motion or `_input` may need a project-specific adapter.
- Advance one empty tick between two presses when the game detects edges by polling. Holding an already pressed action is rejected.
- Private mode is no benchmark. The server caps it at 60 FPS, and on macOS the engine adds its own limit and reports too much GPU time. [Details and a workaround](architecture.md#frame-rate-on-macos).
- Headless mode uses a fixed 60 FPS simulation clock. A game's physics rate is independent. Do not use headless FPS as a performance benchmark or assume repeatability for unseeded games.
- A valid screenshot can be solid black during a transition. Inspect the image and game state before judging visual correctness.
