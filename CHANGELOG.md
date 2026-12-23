# Changelog

## 0.2.0

- Renamed from Godot AI Bridge to Godot Offstage, with new names for the add-on folder, the autoload and the Python module.
- Added an installer and an agent skill, so an AI agent can set up a project from the README.
- Added private mode on macOS. The game renders through Godot's embedded mode without a window.
- `--godot` and `GODOT_BIN` accept `Godot.app`.
- On macOS and Linux the game now stops when the server is killed.
- Fixed sessions on Windows that ended at random with "Mismatched command reply".
- CI runs the engine and rendering tests on macOS.

## 0.1.0

Initial local release.

- Added a Godot editor plug-in with an opt-in runtime and 15 MCP tools.
- Added headless simulation, Windows private rendering and explicit windowed launches.
- Added scene inspection, action stepping, animation sampling and a 3D model studio.
- Added Rover Lab, a local client example, integration tests and an add-on archive builder.

Validated on Godot 4.8 stable for Windows. See [the tool reference](docs/tools.md) for input and timing limits.
