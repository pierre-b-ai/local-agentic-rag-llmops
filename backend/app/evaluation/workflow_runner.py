"""FR : Benchmark apparié Baseline / Agentic, sans modifier le corpus.
EN : Paired Baseline / Agentic benchmark, without modifying the corpus.
"""
import argparse
import json
import random
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from ..config import ROOT_DIR, LLM_MODEL, TOP_K
from ..generation import get_llm
from ..main import validate_model
from ..retrieval import embed_query
from ..rag import run_rag
from .dataset import load_questions
from .metrics import answer_metrics, document_key, retrieval_metrics


def select_rows(rows: list[dict], per_group: int | None, seed: int) -> list[dict]:
    """FR : Échantillonne chaque couple corpus/catégorie sans choisir les réponses.
    EN : Sample each corpus/category pair without selecting by answers.
    """
    if per_group is None:
        return rows
    groups = defaultdict(list)
    for row in rows:
        groups[(row["corpus"], row["category"])].append(row)
    rng = random.Random(seed)
    selected = []
    for key in sorted(groups):
        group = sorted(groups[key], key=lambda row: row["id"])
        selected.extend(rng.sample(group, min(per_group, len(group))))
    rng.shuffle(selected)
    return selected


def evaluate(rows: list[dict], *, model: str, mode: str, reasoning: bool | None,
             progress: bool = False) -> dict:
    records = []
    for i, row in enumerate(rows):
        # FR : Alterne l'ordre pour limiter le biais de cache entre les workflows.
        # EN : Alternate order to reduce cache bias between workflows.
        workflows = ("baseline", "agentic") if i % 2 == 0 else ("agentic", "baseline")
        for workflow in workflows:
            record = {
                "id": row["id"], "corpus": row["corpus"], "category": row["category"],
                "question": row["question"], "expected_answer": row["expected_answer"],
                "expected_documents": row["expected_documents"],
                "answerable": row["answerable"], "workflow": workflow, "metrics": {},
            }
            start = perf_counter()
            try:
                result = run_rag(question=row["question"], collection_name=row["corpus"],
                                 model=model, mode=mode, workflow=workflow, reasoning=reasoning)
                record["total_ms"] = (perf_counter() - start) * 1000
                sources = result["sources"]
                documents = [(s.get("payload") or {}).get("metadata", {}).get("source", "") for s in sources]
                answer = result["answer"]
                abstained = result["status"] == "abstained"
                record.update(answer=answer, status=result["status"],
                              sources=sources, steps=result.get("steps", []),
                              rewrites=result.get("rewrites", 0),
                              search_query=result.get("search_query", row["question"]))
                metrics = answer_metrics(row["expected_answer"], answer,
                                         row["expected_documents"], documents, abstained=abstained)
                if row["answerable"]:
                    metrics["false_abstention"] = float(abstained)
                    expected = {document_key(d) for d in row["expected_documents"]}
                    cited = {document_key(documents[n - 1]) for n in
                             map(int, re.findall(r"\[(\d+)\]", answer))
                             if 1 <= n <= len(documents)}
                    # FR : Indicateur canonique, pas une preuve d'exactitude sémantique.
                    # EN : Canonical-document proxy, not proof of semantic correctness.
                    metrics["canonical_citation_precision"] = len(cited & expected) / len(cited) if cited else 0.0
                metrics.update({f"context_{key}": val for key, val in
                                retrieval_metrics(row["expected_documents"], documents).items()})
                record["metrics"] = metrics
            except Exception as exc:
                record["total_ms"] = (perf_counter() - start) * 1000
                record["error"] = f"{type(exc).__name__}: {exc}"
            records.append(record)
            if progress:
                print(f"[{len(records)}/{2 * len(rows)}] {workflow}: {row['id']} "
                      f"({record['total_ms'] / 1000:.2f} s)", flush=True)
    return {"records": records, "summary": summarize(records)}


def summarize(records: list[dict]) -> dict:
    grouped = defaultdict(list)
    for record in records:
        grouped[record["workflow"]].append(record)
    summary = {}
    for workflow, rows in grouped.items():
        valid = [r for r in rows if "error" not in r]
        times = [r["total_ms"] for r in valid]
        metrics = defaultdict(list)
        for row in valid:
            for name, value in row["metrics"].items():
                metrics[name].append(value)
        summary[workflow] = {
            "count": len(rows), "errors": len(rows) - len(valid),
            "mean_total_ms": mean(times) if times else None,
            "median_total_ms": median(times) if times else None,
            "metrics": {name: {"mean": mean(values), "n": len(values)}
                        for name, values in sorted(metrics.items())},
        }
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["development", "test", "legacy"], default="development")
    parser.add_argument("--corpus")
    parser.add_argument("--per-group", type=int, help="Maximum questions per corpus/category")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--mode", choices=["dense", "bm25", "hybrid"], default="hybrid")
    parser.add_argument("--model", default=LLM_MODEL)
    parser.add_argument("--thinking", choices=["auto", "on", "off"], default="off")
    parser.add_argument("--output", type=Path, default=ROOT_DIR / "reports" / "workflows.json")
    args = parser.parse_args()
    if args.per_group is not None and args.per_group < 1:
        parser.error("--per-group must be positive")
    rows = load_questions([ROOT_DIR / "evals" / name for name in
                           ("dataset.jsonl", "industrial_v2.jsonl")], args.split)
    rows = select_rows([r for r in rows if not args.corpus or r["corpus"] == args.corpus],
                       args.per_group, args.seed)
    if not rows:
        parser.error("No questions selected")
    reasoning = {"auto": None, "on": True, "off": False}[args.thinking]
    # FR : Valide et préchauffe les modèles une fois, hors mesure du RAG.
    # EN : Validate and warm models once, outside measured RAG execution.
    print("Validating and warming models...", flush=True)
    validate_model(args.model, reasoning)
    if args.mode != "bm25":
        embed_query("Model warmup")
    get_llm(args.model, reasoning).invoke("Reply with OK only.")
    result = evaluate(rows, model=args.model, mode=args.mode, reasoning=reasoning, progress=True)
    result["config"] = {
        "split": args.split, "corpus": args.corpus, "per_group": args.per_group,
        "seed": args.seed, "model": args.model, "mode": args.mode, "thinking": args.thinking,
        "top_k": TOP_K, "timing_scope": "warmed direct RAG workflow, excluding API validation",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result["summary"], indent=2))
    if any("error" in row for row in result["records"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
