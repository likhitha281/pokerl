"""Build the static GitHub Pages site into ./site.

The static site runs the real Python PokéRL package in the browser via
Pyodide while Three.js handles the 3D battle presentation.

Usage:

    python scripts/build_site.py
    python -m http.server -d site 8000

Preview:
    http://localhost:8000
"""

import shutil
import zipfile
from pathlib import Path


root = Path(__file__).resolve().parent.parent
out = root / "site"
play_dir = root / "pokerl" / "play"
assets_dir = play_dir / "assets"


# ---------------------------------------------------------------------
# Clean build directory
# ---------------------------------------------------------------------

shutil.rmtree(out, ignore_errors=True)
out.mkdir(parents=True)


# ---------------------------------------------------------------------
# Frontend
# ---------------------------------------------------------------------

shutil.copy(
    play_dir / "index.html",
    out / "index.html",
)

# Copy frontend JavaScript modules.
for js_file in sorted(play_dir.glob("*.js")):
    shutil.copy(
        js_file,
        out / js_file.name,
    )


# ---------------------------------------------------------------------
# Game assets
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

    for f in sorted(
        (root / "pokerl").rglob("*.py")
    ):
        z.write(
            f,
            f.relative_to(root),
        )


# ---------------------------------------------------------------------
# GitHub Pages
# ---------------------------------------------------------------------

(out / ".nojekyll").touch()


# ---------------------------------------------------------------------
# Build summary
# ---------------------------------------------------------------------

zip_size = (
    out / "pokerl.zip"
).stat().st_size // 1024

print()
print("PokéRL static build complete")
print("----------------------------")
print("Output:", out)
print("Python package:", f"{zip_size} KB")
print()
print("Included:")

for path in sorted(out.rglob("*")):
    if path.is_file():
        print(
            " -",
            path.relative_to(out)
        )