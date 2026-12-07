"""FR : Exécute le vrai graphe avec acteurs locaux simulés.
EN : Execute the real graph with simulated local actors.
"""
from qdrant_client.models import ScoredPoint
from app.agent import graph
from app.agent.decisions import Grade


def test_rewrite_then_generate(monkeypatch):
    point = ScoredPoint(id=1, version=0, score=0.1, payload={
        "page_content": "Evidence", "metadata": {"source": "a.pdf", "page": 0}})
    grades = iter([Grade(sufficient=False, relevant=[1]), Grade(sufficient=True, relevant=[1])])
    monkeypatch.setattr(graph, "retrieve", lambda *a, **k: [point])
    monkeypatch.setattr(graph, "grade_evidence", lambda *a: next(grades))
    monkeypatch.setattr(graph, "rewrite_question", lambda *a: "better query")
    monkeypatch.setattr(graph, "generate_answer", lambda *a: "Evidence [1]")
    graph.get_graph.cache_clear()
    result = graph.run_agent("question", "sample", "local", "hybrid")
    assert result["steps"] == ["retrieve", "grade", "rewrite", "retrieve", "grade", "generate"]
    assert result["status"] == "answered"
    assert result["sources"][0]["reference"] == 1


def test_empty_results_abstain(monkeypatch):
    monkeypatch.setattr(graph, "retrieve", lambda *a, **k: [])
    monkeypatch.setattr(graph, "rewrite_question", lambda *a: "better query")
    graph.get_graph.cache_clear()
    result = graph.run_agent("question", "sample", "local", "hybrid")
    assert result["status"] == "abstained"
    assert result["rewrites"] == 1
    assert result["steps"][-1] == "abstain"
