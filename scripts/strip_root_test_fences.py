from pathlib import Path

root = Path(__file__).resolve().parents[1]
for path in root.glob("test_*.py"):
    try:
        text = path.read_text(encoding="utf-8")
    except Exception:
        continue
    lines = text.splitlines()
    changed = False
    if lines and lines[0].strip().startswith("```"):
        lines = lines[1:]
        changed = True
    if lines and lines[-1].strip().startswith("```"):
        lines = lines[:-1]
        changed = True
    if changed:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Stripped fences from {path.name}")
