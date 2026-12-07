"""FR : Charge les jeux JSONL et respecte leurs partitions déclarées.
EN : Load JSONL datasets and honor their declared splits.
"""
import json
from pathlib import Path


def load_questions(paths: list[Path], split: str) -> list[dict]:
    rows = []
    seen = set()
    for path in paths:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                row = json.loads(line)
                if row["id"] in seen:
                    raise ValueError(f"Duplicate evaluation ID: {row['id']}")
                seen.add(row["id"])
                label = row.get("split", "legacy")
                if split == "all" or label == split:
                    rows.append(row)
    if not rows:
        raise ValueError("No evaluation questions match the selection.")
    return rows
