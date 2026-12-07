"""The templates under src/separation_planner/templates/ are canonical (they ship in the wheel).
This copies them into each skill's templates/ folder so agents can read them; tests fail if the copies drift."""
import pathlib, shutil
ROOT = pathlib.Path(__file__).resolve().parents[1]; SRC = ROOT / "src/separation_planner/templates"
for dst in (ROOT / "skills").glob("*/templates"):
    for f in dst.glob("*.md"):
        if (SRC / f.name).exists(): shutil.copy(SRC / f.name, f); print("synced", f.relative_to(ROOT))
