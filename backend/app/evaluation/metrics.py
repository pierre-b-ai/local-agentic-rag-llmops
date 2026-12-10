"""FR : Métriques déterministes ; références canoniques, pas jugements exhaustifs.
EN : Deterministic metrics; canonical references, not exhaustive judgments.
"""
import math
import re
import unicodedata
from pathlib import PurePosixPath
from ..answer_status import is_abstention


def document_key(path: str) -> str:
    # FR : Les corpus sont évalués séparément ; leurs noms de fichier sont uniques.
    # EN : Corpora are evaluated separately; their filenames are unique.
    return PurePosixPath(path.replace("\\", "/")).name


def retrieval_metrics(expected: list[str], retrieved: list[str]) -> dict:
    relevant = {document_key(p) for p in expected}
    ranked = list(dict.fromkeys(document_key(p) for p in retrieved if p))
    if not relevant:
        return {}
    hits = [int(p in relevant) for p in ranked]
    dcg = sum(hit / math.log2(i + 2) for i, hit in enumerate(hits))
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(relevant), len(ranked))))
    return {
        "hit": float(any(hits)),
        "recall": sum(hits) / len(relevant),
        "precision": sum(hits) / len(ranked) if ranked else 0.0,
        "mrr": next((1 / (i + 1) for i, h in enumerate(hits) if h), 0.0),
        "ndcg": dcg / ideal if ideal else 0.0,
    }


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    # FR : Notations équivalentes de température, sans modifier la valeur numérique.
    # EN : Equivalent temperature notation without changing numeric values.
    text = re.sub(r"(?<=\d)\s*(?:°\s*|deg\.?\s+|degrees?\s+)([cf])\b", r" deg \1", text)
    return " ".join(text.split())


def answer_metrics(expected: str | None, answer: str, expected_docs: list[str],
                   retrieved: list[str], *, abstained: bool | None = None) -> dict:
    """FR : Vérifications lexicales/citations, pas une validation sémantique.
    EN : Lexical/citation checks, not semantic correctness judgments.
    """
    refs = {int(n) for n in re.findall(r"\[(\d+)\]", answer)}
    valid = {n for n in refs if 1 <= n <= len(retrieved)}
    cited = [retrieved[n - 1] for n in valid]
    if abstained is None:
        abstained = is_abstention(answer)
    result = {"abstained": float(abstained),
              "citation_validity": len(valid) / len(refs) if refs else 0.0}
    if expected is None:
        result["correct_abstention"] = float(abstained)
    else:
        parts = [normalize(part) for part in expected.split(";") if part.strip()]
        # FR : Empêche les correspondances numériques partielles (4.5 / 14.5).
        # EN : Avoid partial numeric matches (4.5 / 14.5).
        result["reference_match"] = float(not abstained and bool(parts) and all(
            re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", normalize(answer)) for p in parts))
        result["citation_recall"] = retrieval_metrics(expected_docs, cited).get("recall", 0.0)
        result["answered"] = float(not abstained)
    return result
