"""FR : Exécute le vrai graphe avec acteurs locaux simulés.
EN : Execute the real graph with simulated local actors.
"""
import pytest
from qdrant_client.models import ScoredPoint
from app.agent import graph
from app.agent.decisions import Grade


@pytest.mark.parametrize("reasoning", [None, True, False])
def test_rewrite_then_generate(monkeypatch, reasoning):
    point = ScoredPoint(id=1, version=0, score=0.1, payload={
        "page_content": "Evidence", "metadata": {"source": "a.pdf", "page": 0}})
    grades = iter([Grade(sufficient=False, relevant=[1], missing=["confirmed failure mechanism"]),
                   Grade(sufficient=True, relevant=[1])])
    monkeypatch.setattr(graph, "retrieve", lambda *a, **k: [point])
    received = []
    def grade(*args):
        received.append(args[-1])
        return next(grades)

    def rewrite(*args, **kwargs):
        assert kwargs["missing"] == ["confirmed failure mechanism"]
        received.append(args[-1])
        return "better query"

    def generate(*args):
        received.append(args[-1])
        return "Evidence [1]"

    monkeypatch.setattr(graph, "grade_evidence", grade)
    monkeypatch.setattr(graph, "rewrite_question", rewrite)
    monkeypatch.setattr(graph, "generate_answer", generate)
    graph.get_graph.cache_clear()
    result = graph.run_agent("question", "sample", "local", "hybrid", reasoning)
    assert received == [reasoning] * 4
    assert result["steps"] == ["retrieve", "grade", "rewrite", "retrieve", "grade", "generate"]
    assert result["status"] == "answered"
    assert result["sources"][0]["reference"] == 1


def test_empty_results_abstain(monkeypatch):
    monkeypatch.setattr(graph, "retrieve", lambda *a, **k: [])
    monkeypatch.setattr(graph, "rewrite_question", lambda *a, **k: "better query")
    graph.get_graph.cache_clear()
    result = graph.run_agent("question", "sample", "local", "hybrid")
    assert result["status"] == "abstained"
    assert result["rewrites"] == 1
    assert result["steps"][-1] == "abstain"


def test_targeted_retry_preserves_prior_evidence(monkeypatch):
    first = ScoredPoint(id=1, version=0, score=0.1, payload={
        "page_content": "Verification disposition: accepted", "metadata": {"source": "a.pdf"}})
    second = ScoredPoint(id=2, version=0, score=0.1, payload={
        "page_content": "Confirmed fault: cavitation", "metadata": {"source": "b.pdf"}})
    question = "Give the fault and disposition."
    answers = iter([Grade(sufficient=False, relevant=[1], missing=["confirmed fault"]),
                    Grade(sufficient=True, relevant=[1, 2])])
    def retrieve(query, *args, **kwargs):
        return [first] if query == question else [second]
    def grade(q, context, *args):
        assert q == question
        if "cavitation" in context:
            assert "accepted" in context
        return next(answers)
    def rewrite(q, previous, model, reasoning, missing):
        assert missing == ["confirmed fault"]
        return "confirmed fault"
    monkeypatch.setattr(graph, "retrieve", retrieve)
    monkeypatch.setattr(graph, "grade_evidence", grade)
    monkeypatch.setattr(graph, "rewrite_question", rewrite)
    monkeypatch.setattr(graph, "generate_answer", lambda *args: "cavitation [2]; accepted [1]")
    result = graph.run_agent(question, "sample", "local", "hybrid", False)
    assert result["status"] == "answered"
    assert len(result["sources"]) == 2


def test_negative_regrade_retains_evidence_for_generation(monkeypatch):
    point = ScoredPoint(id=1, version=0, score=0.1, payload={"page_content": "Evidence"})
    grades = iter([Grade(sufficient=False, relevant=[1]), Grade(sufficient=False, relevant=[])])
    monkeypatch.setattr(graph, "retrieve", lambda *a, **k: [point])
    monkeypatch.setattr(graph, "grade_evidence", lambda *a: next(grades))
    monkeypatch.setattr(graph, "rewrite_question", lambda *a, **k: "new query")
    monkeypatch.setattr(graph, "generate_answer", lambda *a: "Evidence [1]")
    result = graph.run_agent("question", "sample", "local", "hybrid")
    assert result["status"] == "answered"
    assert result["rewrites"] == 1
    assert result["steps"][-1] == "generate"
    assert len(result["sources"]) == 1


def test_generator_abstention_uses_remaining_retry(monkeypatch):
    point = ScoredPoint(id=1, version=0, score=0.1, payload={"page_content": "Evidence"})
    generated = iter(["Insufficient evidence", "Evidence [1]"])
    monkeypatch.setattr(graph, "retrieve", lambda *a, **k: [point])
    monkeypatch.setattr(graph, "grade_evidence", lambda *a: Grade(sufficient=True, relevant=[1]))
    monkeypatch.setattr(graph, "rewrite_question", lambda *a, **k: "new query")
    monkeypatch.setattr(graph, "generate_answer", lambda *a: next(generated))
    result = graph.run_agent("ORDER-1-ABC question", "sample", "local", "hybrid")
    assert result["status"] == "answered"
    assert result["steps"].count("generate") == 2
    assert result["rewrites"] == 1
    assert "order-1-abc" in result["search_query"]
