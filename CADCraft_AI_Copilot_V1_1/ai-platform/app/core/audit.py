import json
from datetime import datetime, timezone
from pathlib import Path
LOG = Path(__file__).resolve().parents[2] / "data" / "audit.jsonl"
def record(event: dict):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"timestamp": datetime.now(timezone.utc).isoformat(), **event}, ensure_ascii=False) + "\n")
