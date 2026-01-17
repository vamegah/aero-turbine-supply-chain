from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
target_dir = root / "tests" / "unit" / "added_root_tests"
target_dir.mkdir(parents=True, exist_ok=True)
for path in root.glob("test_*.py"):
    dest = target_dir / path.name
    print(f"Moving {path} -> {dest}")
    shutil.move(str(path), str(dest))
print("Done")
