"""Build the static PokéRL GitHub Pages site into ./site.

The browser runs the real Python battle engine through Pyodide while
Three.js handles the 3D presentation.

Usage:

    python scripts/build_site.py
    python -m http.server -d site 8000
"""

import shutil
import zipfile
from pathlib import Path


root = Path(__file__).resolve().parent.parent
out = root / "site"

play_dir = root / "pokerl" / "play"
assets_dir = play_dir / "assets"


# ---------------------------------------------------------------------
# Clean output
# ---------------------------------------------------------------------

shutil.rmtree(
    out,
    ignore_errors=True,
)

out.mkdir(
    parents=True,
    exist_ok=True,
)


# ---------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------

shutil.copy(
    play_dir / "index.html",
    out / "index.html",
)


# ---------------------------------------------------------------------
# JavaScript modules
# ---------------------------------------------------------------------

for js_file in sorted(
    play_dir.glob("*.js")
):
    shutil.copy(
        js_file,
        out / js_file.name,
    )


# ---------------------------------------------------------------------
# Models / textures / audio
# ---------------------------------------------------------------------

if assets_dir.exists():
    shutil.copytree(
        assets_dir,
        out / "assets",
    )


# ---------------------------------------------------------------------
# Python package for Pyodide
# ---------------------------------------------------------------------

with zipfile.ZipFile(
    out / "pokerl.zip",
    "w",
    zipfile.ZIP_DEFLATED,
) as z:

    for file in sorted(
        (root / "pokerl").rglob("*.py")
    ):
        z.write(
            file,
            file.relative_to(root),
        )


# ---------------------------------------------------------------------
# GitHub Pages
# ---------------------------------------------------------------------

(out / ".nojekyll").touch()


# ---------------------------------------------------------------------
# Build report
# ---------------------------------------------------------------------

zip_size = (
    out / "pokerl.zip"
).stat().st_size // 1024


print()
print("PokéRL static build complete")
print("=" * 40)

print("Output:", out)
print("Python package:", f"{zip_size} KB")

print()
print("Files:")

for path in sorted(
    out.rglob("*")
):
    if path.is_file():

        relative = path.relative_to(out)

        size = path.stat().st_size // 1024

        print(
            f" - {relative} ({size} KB)"
        )