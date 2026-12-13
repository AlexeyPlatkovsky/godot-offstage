# Security and privacy

Run this development tool only on a trusted machine and with trusted Godot projects.

- The host selects a project and an executable. MCP tools cannot replace them or run arbitrary shell commands. The server uses stdio and local files. It opens no network listener.
- This is not a sandbox. Opening a project can execute scripts, native extensions, plug-ins, autoloads and custom property getters. The game inherits the server's environment and OS permissions. Launch the server without unrelated credentials.
- Scene selection is scoped to project resources. A loaded model can contain scripts. Inspect unfamiliar projects and assets before launching them.
- The add-on passes a temporary save directory to cooperating games. The engine's normal `user://` directory remains available. Read [save handling](docs/setup.md#save-data).
- A private desktop provides window isolation only. Other processes running as the same user can potentially read or modify the session files.
- Logs, properties and screenshots are returned to the MCP client. A hosted AI client may send them to its provider. Use the included local test client for offline checks after dependencies are installed.
- Stop the game before closing the client. Exclude development tools from release packages by disabling the plug-in and removing the add-on from the export where appropriate.

Report vulnerabilities privately to the repository owner. Include the affected version, platform and minimal reproduction. Remove personal paths, credentials and user data from logs.
