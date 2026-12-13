# Contributing

Start from the repository root. Install the standard Godot 4.8 editor, Python 3.11 or newer, uv and Git LFS. Keep the editor closed during headless imports.

## Local checks

```powershell
$env:GODOT_BIN = 'D:\godot\4.8-stable\Godot_v4.8-stable_win64.exe'
uv sync --locked
$env:BRIDGE_GPU = '1'
uv run --locked python -m unittest discover -s tests -v
uv run --locked python examples/client.py --mode private
uv run --locked python tools/package.py
```

Open the three files under `artifacts/`. The lab should show a centered rover and a cyan standby beacon. The close view should show the orange active beacon after movement. The studio should show the full robot, including both feet and the antenna.

| Test group | Requirements | Coverage |
| --- | --- | --- |
| `test_session`, `test_process` | Python dependencies | Paths, malformed results, timeouts, cleanup, desktop identity |
| `test_package`, `test_install` | Python, Godot for integration | Reproducible ZIP, independent project, editor enable and disable, GLB import and rigid body steps |
| `test_engine` | `GODOT_BIN` | Lab state, input, cameras, animation poses, pause, restart and errors |
| `test_mcp` | SDK, Godot for live calls | Initialization, schemas, tool results and error recovery over stdio |
| GPU cases | Windows, `GODOT_BIN`, `BRIDGE_GPU=1` | Real model and game captures, image transport, camera changes |
| `test_docs` | Python dependencies and LFS images | Local links, tool coverage and configuration examples |

With `GODOT_BIN` unset, engine-dependent checks skip explicitly. CI runs the portable subset. Review skipped tests before declaring a release. A Windows run skips the check for rejection of private mode on other systems.

## Updating the project

- Add a failing test for the behavior first. Use a temporary project for tests that import assets or change editor state.
- Keep the add-on directory self-contained. Do not hardcode the demo path or assume the target project's renderer, save layout or input names.
- Keep terminal diagnostics on stderr. MCP owns stdout.
- Regenerate the example PNGs from the working demo with `uv run --locked python examples/client.py --mode private --output docs/images`. Inspect every image. Avoid editing captures by hand.
- For dependency changes update `pyproject.toml` and run `uv lock`. For releases keep the version in sync with `plugin.cfg` and update [the changelog](CHANGELOG.md).
- The package command writes a deterministic ZIP to `dist/`. Inspect its contents and test a clean install. The archive excludes the server, lab, tests and local caches.
