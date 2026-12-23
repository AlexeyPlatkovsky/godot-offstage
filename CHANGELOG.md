# Changelog

All notable changes are listed here, newest first. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.1] - 2026-12-23

First version that was run on a real Mac: an Apple M5 Pro with macOS 27.2 and Godot 4.8 stable. macOS support stays experimental.

### Fixed

- Private mode on macOS no longer logs `Condition "cmd.size() != 3" is true` in every game. Godot ignored the display settings because of it, and a project with HiDPI turned off rendered at half size.
- The setup check no longer fails when Godot finishes the import and then crashes while closing. It reports a note instead. A failed import still stops the check, now with Godot's last output.
- The tests accept `Godot.app` as `GODOT_BIN` everywhere.

### Documentation

- Private mode must not be used for performance numbers. The architecture guide explains why and shows a workaround.
- C# projects need `dotnet build` before the setup check.

## [0.2.0] - 2026-12-23

### Added

- Experimental private mode on macOS, not yet run on a real Mac. The game renders through Godot's embedded mode without a window.
- An installer and an agent skill, so an AI agent can set up a project from the README.
- A setup check that takes a first picture and fails on errors in the log or on writes to the real saves.
- `--godot` and `GODOT_BIN` accept `Godot.app`.

### Changed

- **Breaking:** renamed from Godot AI Bridge to Godot Offstage. To move over, disable the old plug-in, delete `addons/godot_ai_bridge` and the old MCP entry, then run the installer.

  | 0.1.0 | 0.2.0 |
  | --- | --- |
  | `addons/godot_ai_bridge` | `addons/godot_offstage` |
  | Autoload `GodotAIBridge` | Autoload `GodotOffstage` |
  | `python -m bridge` | `python -m offstage` |
  | `BRIDGE_GPU` | `OFFSTAGE_GPU` |

- On macOS and Linux the game now stops when the server is killed.

### Fixed

- Sessions on Windows that ended at random with "Mismatched command reply".

## [0.1.0] - 2026-12-14

Initial local release, validated on Godot 4.8 stable for Windows.

### Added

- A Godot editor plug-in with an opt-in runtime and 15 MCP tools.
- Headless simulation, Windows private rendering and explicit windowed launches.
- Scene inspection, action stepping, animation sampling and a 3D model studio.
- Rover Lab, a local client example, integration tests and an add-on archive builder.
