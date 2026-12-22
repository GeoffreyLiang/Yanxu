import importlib
import json
import sys
from pathlib import Path

mod = importlib.import_module(sys.argv[1])
pts = json.loads(Path(__file__).with_name("sample.json").read_text(encoding="utf8"))
rows = [{k: v for k, v in p.items() if k != "truth"} for p in pts]
original = json.loads(json.dumps(rows))
out = mod.apply(rows, 1.0)
ok = (
    out != rows
    and rows == original
    and len(rows) == len(out)
    and all(set(r.keys()) == {"x", "y", "z", "rgb"} and len(r["rgb"]) == 3 for r in out)
)
print(json.dumps({"ok": ok}))
