# Architecture

The checkout contains two independent parts. A Godot editor plug-in registers a small runtime autoload. A local Python process serves MCP over stdio. The add-on uses GDScript and needs no Python installation on the game side.

```mermaid
sequenceDiagram
    participant A as Agent or test client
    participant B as Python MCP server
    participant S as Temporary session directory
    participant G as Godot runtime
    A->>B: start_game
    B->>S: Create launch marker and save folder
    B->>G: Launch editor binary as a game
    G->>S: Publish ready.json
    B->>S: Read status
    B-->>A: Engine and scene metadata
    A->>B: step with actions
    B->>S: Publish request.json
    S-->>G: Read one command
    G->>G: Run N ticks and pause
    G->>S: Publish reply.json
    S-->>B: Match sequence number
    B-->>A: Tick count and pause state
    A->>B: screenshot
    B->>S: Publish capture request
    G->>S: Write PNG then publish reply
    B-->>A: MCP image content
    A->>B: stop_game
    B->>G: Request quit and wait
    B->>S: Remove temporary files
```

## Runtime activation

`plugin.gd` registers `GodotOffstage` when enabled. Disabling removes only the matching autoload. `runtime.gd` disables its processing in `_ready` unless it is running in the editor binary as a game with a session argument and a launch marker. A normal launch, the editor itself and exported builds have no active message loop.

The session directory is an IPC convenience for processes with the same local trust level. It provides no authentication or sandbox. The server creates a unique directory per launch. Files never need to be written inside the target project for command transport.

## Command contract

- Protocol version 1. The Python side holds a reentrant lock while exchanging one command. A request contains `id`, `op` and `args`. IDs start at 1. A response contains the matching `id` and a `result` object. Application errors set `result.error`.
- Both sides finish writing temporary files before renaming them. A screenshot reply names the expected file for that request ID. The server checks the filename, size and PNG integrity before sending the bytes.
- Requests are capped at 65,536 serialized characters. JSON replies are capped at 4 MiB. PNGs are limited to 24 MiB and 16,777,216 pixels. Ordinary commands have a 30-second deadline. Stepping allows additional time based on the initial physics rate.
- An invalid command leaves the session usable. An out-of-order reply, dead process or timeout ends it. Commands are never retried automatically because the game may already have applied an input.

## Stepping and cameras

The autoload processes commands while the tree is paused. A step presses the requested actions and unpauses the tree. At the boundary after the last physics integration it pauses the tree and releases the actions. The integration suite checks both scene counters and a falling rigid body to catch lost updates.

The studio instantiates the supplied 3D scene, finds animation players and merges visible geometry bounds in world space. The camera fits all eight corners against its field of view. The fit uses the initial pose. Moving an animated mesh far beyond those bounds can require a larger distance. Capture waits for `RenderingServer.frame_post_draw` and reads the main viewport.

## Process ownership

Windows launches the process suspended, assigns it to a kill-on-close job and resumes it. The job owns child processes too.

macOS and Linux start the game in its own process group. A small guard process waits on a pipe held by the server. The pipe closes even if the server is killed, and the guard then stops the group.

## Private mode

On Windows the launcher sets `STARTUPINFO.lpDesktop` before any game window can be created. The input desktop is never switched.

On macOS the launcher starts Godot with `--embedded`. The editor uses this mode to show a running game inside its own window, so the game process has no window or Dock icon and does not activate. It renders into a layer that nobody displays. Godot requires an editor on the other end, and `offstage/embedded.py` takes that role:

- It listens on a Unix socket in a directory only the current user can open. There is no network port.
- It sets the display scale to 1. Otherwise Godot assumes a Retina screen and halves the frame of a project that disables HiDPI.
- It reads and discards debugger messages. Script errors still reach the game log and do not pause the game.

`OS.has_feature("embedded_in_editor")` and `Engine.is_embedded_in_editor()` return true in this mode. A game that changes its behavior there will do so here too. Requests to resize the window or change its mode are ignored. `--embedded` is internal to the engine, so check it when moving to another Godot version.

This mode was tested with Godot 4.8 stable on one Mac, an Apple M5 Pro with macOS 27.2: real frames, no window and no change of focus.

### Frame rate on macOS

Do not take performance numbers from private mode as it is. The server passes `--max-fps 60`. Without that cap the tested Mac still presented exactly 120 frames per second despite `--disable-vsync`, and the measured GPU time was too high: about 5.3 ms against 1.85 ms for the same game in a window.

A game that has to be measured out of sight can detach its main viewport from the screen itself:

```gdscript
var root := get_tree().root.get_viewport_rid()
Engine.max_fps = 0
RenderingServer.viewport_set_update_mode(root, RenderingServer.VIEWPORT_UPDATE_ALWAYS)
RenderingServer.viewport_attach_to_screen(root, Rect2(), DisplayServer.INVALID_SCREEN)
```

That game then ran at 537 frames per second with the same GPU time as in a window, and screenshots keep working. The add-on does not do this on its own, because it changes how the game presents its frames and Offstage is a tool for checks, not for benchmarks.
