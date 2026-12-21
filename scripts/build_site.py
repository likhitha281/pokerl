"""Build the static GitHub Pages site into ./site (index.html + pokerl.zip). The page runs the real Python
package in the browser via Pyodide, so there is no server and no separate JS port of the simulator.

    python scripts/build_site.py && python -m http.server -d site 8000     # preview at http://localhost:8000
"""
import shutil
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent.parent
out = root / "site"
shutil.rmtree(out, ignore_errors=True)
out.mkdir()
shutil.copy(root / "pokerl/play/index.html", out / "index.html")
with zipfile.ZipFile(out / "pokerl.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted((root / "pokerl").rglob("*.py")):
        z.write(f, f.relative_to(root))
(out / ".nojekyll").touch()
print("built", out, f"({(out / 'pokerl.zip').stat().st_size // 1024} KB zip)")
