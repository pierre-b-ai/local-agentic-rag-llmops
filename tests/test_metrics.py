"""FR : Cas métriques connus, doublons et abstention.
EN : Known metric cases, duplicates and abstention.
"""
import pytest
from app.evaluation.metrics import retrieval_metrics, answer_metrics
from app.evaluation.dataset import load_questions
from app.config import ROOT_DIR


def test_unique_document_metrics():
    result = retrieval_metrics(["data/a.pdf", "data/b.pdf"], ["wrong.md", "a.pdf", "a.pdf"])
    assert result["recall"] == 0.5
    assert result["mrr"] == 0.5
    assert result["precision"] == 0.5
    assert retrieval_metrics([], ["a"]) == {}


def test_answer_and_citations():
    result = answer_metrics("4.5 mm/s", "4.5 mm/s [2] [9]", ["a.pdf"], ["b.pdf", "a.pdf"])
    assert result["reference_match"] == 1
    assert result["citation_validity"] == 0.5
    assert result["citation_recall"] == 1
    assert answer_metrics("4.5 mm/s", "14.5 mm/s [1]", ["a.pdf"], ["a.pdf"])["reference_match"] == 0
    assert answer_metrics(None, "Insufficient evidence.", [], [])["correct_abstention"] == 1


@pytest.mark.parametrize(("split", "count"), [("development", 36), ("test", 54), ("legacy", 225)])
def test_dataset_splits(split, count):
    paths = [ROOT_DIR / "evals" / p for p in ("dataset.jsonl", "industrial_v2.jsonl")]
    assert len(load_questions(paths, split)) == count


def test_equivalent_units_and_abstention_variants():
    assert answer_metrics("1.55 deg C", "1.55 °C [1]", ["a"], ["a"])["reference_match"] == 1
    assert answer_metrics("1.55 deg C", "11.55 °C [1]", ["a"], ["a"])["reference_match"] == 0
    assert answer_metrics("1.55 deg C", "1.55 °F [1]", ["a"], ["a"])["reference_match"] == 0
    for answer in ["Insufficient evidence", "Answer: Insufficient evidence.", "INSUFFICIENT EVIDENCE!"]:
        assert answer_metrics(None, answer, [], [])["correct_abstention"] == 1
    assert answer_metrics(None, "The value is 4.5 [1]. Insufficient evidence for the rest.", [], [])["abstained"] == 0
