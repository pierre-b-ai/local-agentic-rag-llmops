"""FR : Compare les modes sur les mêmes questions, avec export JSON.
EN : Compare modes on identical questions, with JSON export.
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from time import perf_counter
from datetime import datetime, timezone

from ..config import ROOT_DIR, TOP_K, LLM_MODEL
from ..retrieval import retrieve
from ..rag import build_context
from ..generation import generate_answer
from .dataset import load_questions
from .metrics import retrieval_metrics, answer_metrics


def evaluate(rows: list[dict], modes: list[str], *, model: str, top_k: int,
             generation: bool = False) -> dict:
    records = []
    for mode in modes:
        for row in rows:
            record = {"id": row["id"], "corpus": row["corpus"],
                      "category": row["category"], "mode": mode, "model": model,
                      "answerable": row["answerable"], "metrics": {}}
            start = perf_counter()
            try:
                points = retrieve(row["question"], row["corpus"], top_k, mode)
                record["retrieval_ms"] = (perf_counter() - start) * 1000
                retrieved = [(p.payload or {}).get("metadata", {}).get("source", "") for p in points]
                record["retrieved"] = retrieved
                record["metrics"].update(retrieval_metrics(row["expected_documents"], retrieved))
                if generation:
                    start_generation = perf_counter()
                    answer = generate_answer(row["question"], build_context(points), model) if points else "Insufficient evidence."
                    record["generation_ms"] = (perf_counter() - start_generation) * 1000
                    record["answer"] = answer
                    record["metrics"].update(answer_metrics(row["expected_answer"], answer,
                                                            row["expected_documents"], retrieved))
            except Exception as exc:
                # FR : Une erreur d'infrastructure n'est pas un échec de pertinence.
                # EN : Infrastructure errors are not relevance failures.
                record["error"] = type(exc).__name__ + ": " + str(exc)
            record["total_ms"] = (perf_counter() - start) * 1000
            records.append(record)
    return {"records": records, "summary": summarize(records)}


def summarize(records: list[dict]) -> dict:
    grouped = defaultdict(list)
    for record in records:
        grouped[f"{record['model']}:{record['mode']}"].append(record)
    summary = {}
    for key, rows in grouped.items():
        valid = [r for r in rows if "error" not in r]
        values = defaultdict(list)
        for row in valid:
            for metric, value in row["metrics"].items():
                values[metric].append(value)
        summary[key] = {"count": len(rows), "errors": len(rows) - len(valid),
                        "mean_total_ms": mean(r["total_ms"] for r in valid) if valid else None,
                        "metrics": {k: {"mean": mean(v), "n": len(v)} for k, v in values.items()}}
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["development", "test", "legacy", "all"], default="development")
    parser.add_argument("--corpus")
    parser.add_argument("--modes", nargs="+", choices=["dense", "bm25", "hybrid"], default=["dense", "bm25", "hybrid"])
    parser.add_argument("--model", default=LLM_MODEL)
    parser.add_argument("--top-k", type=int, default=TOP_K)
    parser.add_argument("--generation", action="store_true")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--output", type=Path, default=ROOT_DIR / "reports" / "evaluation.json")
    args = parser.parse_args()
    if args.top_k < 1 or (args.limit is not None and args.limit < 1):
        parser.error("top-k and limit must be positive")
    rows = load_questions([ROOT_DIR / "evals" / name for name in ("dataset.jsonl", "industrial_v2.jsonl")], args.split)
    rows = [r for r in rows if not args.corpus or r["corpus"] == args.corpus][:args.limit]
    if not rows:
        parser.error("No questions selected")
    result = evaluate(rows, args.modes, model=args.model, top_k=args.top_k, generation=args.generation)
    result["config"] = {"split": args.split, "top_k": args.top_k, "generation": args.generation,
                        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                        "corpus": args.corpus, "limit": args.limit}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result["summary"], indent=2))
    if any(r.get("error") for r in result["records"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
