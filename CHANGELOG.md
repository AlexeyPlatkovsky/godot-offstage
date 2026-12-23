# Changelog

All notable changes are listed here, newest first. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] - 2026-12-23

### Added

- Private mode on macOS. The game renders through Godot's embedded mode without a window.
- An installer and an agent skill, so an AI agent can set up a project from the README.
- A setup check that takes a first picture and fails on errors in the log or on writes to the real saves.
- `--godot` and `GODOT_BIN` accept `Godot.app`.
- CI runs the engine and rendering tests on macOS.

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
