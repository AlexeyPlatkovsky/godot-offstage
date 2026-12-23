# Setup and troubleshooting

## Choose the target

Use the Godot 4.8 editor executable, for a C# project the .NET one. The .NET editor was tested on macOS only. The Python server launches a game with this executable and needs to own the process until it exits. On Windows the console wrapper and shell scripts are rejected. On macOS give either `Godot.app` or the executable inside it. Do not use an export template.

| Setting | Example | Purpose |
| --- | --- | --- |
| `uv --directory` | `D:/tools/godot-offstage` | This checkout with `pyproject.toml` and `offstage/` |
| `--godot` or `GODOT_BIN` | `D:/godot/4.8-stable/Godot_v4.8-stable_win64.exe`, `/Applications/Godot.app` | Native editor executable |
| `--project` | `D:/games/MyLab` | Target directory containing `project.godot` |

The sample configuration points both directories at this repository. With a different game, change the last directory. Avoid storing absolute project or engine paths in shared credentials or private project files.

## Connect an MCP client

From the checkout, run `uv sync --locked`. If the client cannot find `uv`, use the absolute path returned by `Get-Command uv` or, on macOS, `which uv`. Desktop apps on macOS often do not see the terminal's `PATH`. The server speaks MCP on standard input and output. Running it in a terminal without a client leaves it waiting for messages.

For Codex, merge [this setting](../examples/codex.toml) into the appropriate `config.toml`. Keep other server entries intact. See the [Codex MCP guide](https://developers.openai.com/codex/mcp/) for configuration scopes and timeouts.

```toml
[mcp_servers.godot_offstage]
command = "uv"
args = [
  "--directory", "D:/tools/godot-offstage",
  "run", "--locked", "python", "-m", "offstage",
  "--godot", "D:/godot/4.8-stable/Godot_v4.8-stable_win64.exe",
  "--project", "D:/tools/godot-offstage",
]
startup_timeout_sec = 30
tool_timeout_sec = 90
```

For clients using `mcpServers`, merge the `godot_offstage` entry from [mcp.json](../examples/mcp.json). A client with a different schema can use the same command and argument array. Refresh the client. Check that it lists 15 tools and try `start_game`, `status`, then `stop_game`.

## Install or remove the plug-in

`python -m offstage.install` does all of this, as described in [the README](../README.md#instructions-for-ai-agents). To do it by hand:

1. Run `uv run --locked python tools/package.py` in this checkout.
2. Extract the resulting ZIP into the target project. Check that `addons/godot_offstage/plugin.cfg` is directly below the project root. The archive includes the add-on and MIT license. The server stays in the original checkout.
3. Open the target in Godot and wait for scanning and imports to finish. In **Project → Project Settings → Plugins**, enable **Godot Offstage**. Verify `GodotOffstage` appears under **Globals → Autoload**. The lab already has it enabled.
4. Stop any running session before an upgrade. To uninstall, disable the plug-in first, verify that its autoload is gone and then remove only its add-on directory.

Enabling the plug-in registers the runtime using [Godot's editor plug-in API](https://docs.godotengine.org/en/stable/tutorials/plugins/editor/making_plugins.html#registering-autoloads-singletons-in-plugins). There is no permanent server in the editor. Running with F5 keeps the runtime disabled.

## Save data

Offstage gives each launch a fresh directory in `OS.get_cmdline_user_args()` after `--save-dir`. The demo stores no progress. A third-party project must explicitly use this directory for every save, setting, backup and autosave it wants isolated. Use a disposable OS profile if you cannot verify the project's behavior.

```gdscript
func save_root() -> String:
    var args := OS.get_cmdline_user_args()
    var i := args.find("--save-dir")
    if i >= 0 and i + 1 < args.size():
        return args[i + 1]
    return "user://"


func profile_path() -> String:
    return save_root().path_join("profile.json")
```

Resolve paths before reading any profile, including in autoloads. Starting paused does not suppress `_ready()`. The temporary directory disappears on normal shutdown. A restart gets a fresh directory. [Read the security notes](../SECURITY.md).

## Common failures

| Symptom | Check |
| --- | --- |
| No tools | Confirm the client can run `uv`, check `--directory` and run the example client first. |
| Timeout waiting for `ready.json` | Check the autoload, imports and startup errors. An existing autoload with the same name is left alone. |
| A model cannot load | Import it in Godot first. Use a `res://` path and a 3D root with visible geometry. |
| A screenshot fails | Use `private` on Windows and macOS or manually select `windowed`. Check graphics driver support. Headless rendering produces no pixels. |
| The actor did not move | Check its input map, paused state, collisions and polling code. Raw keyboard handlers do not receive action presses. |
| `--check` cannot find a C# class | Run `dotnet build` in the project first. The import does not compile scripts. |
| The process exits early | Check the returned log tail. Reopen the project directly only if it is safe to use its normal saves. |
| Windows denies a private desktop or job | Run in an interactive desktop session with permission to create a desktop and a child job. The launcher will not switch to visible mode. |
| macOS blocks Godot at first launch | Open the app once from Finder and confirm it. Offstage cannot answer a system dialog. |
| Images show text pointers after cloning | Install Git LFS and run `git lfs pull` if the remote contains the LFS objects. |
