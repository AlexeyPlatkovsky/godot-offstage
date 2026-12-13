"""Build a reproducible add-on archive without Python, game files or import caches."""

from pathlib import Path
import tomllib
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
ADDON = Path("addons/godot_ai_bridge")


def build(destination: Path) -> Path:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    version = project["project"]["version"]
    destination.mkdir(exist_ok=True, parents=True)
    archive = destination / f"godot-ai-bridge-{version}.zip"
    files = {file.relative_to(ROOT): file for file in sorted((ROOT / ADDON).iterdir())
             if file.suffix in (".gd", ".tscn", ".uid", ".cfg") and file.is_file()}
    files[ADDON / "LICENSE"] = ROOT / "LICENSE"
    with ZipFile(archive, "w") as zipped:
        for path, source in files.items():
            info = ZipInfo(path.as_posix())
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            zipped.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED)
    return archive


if __name__ == "__main__":
    print(build(ROOT / "dist"))
