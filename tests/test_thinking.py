"""FR : Vérifie le contrat Thinking sans inférence ni accès réseau.
EN : Verify the Thinking contract without inference or network access.
"""
from app import generation, main, rag
from qdrant_client.models import ScoredPoint
import pytest


def test_model_controls():
    assert main.boolean_thinking_options("model", {"thinking": {"values": [True, False]}}) == [True, False]
    assert main.boolean_thinking_options("model", {"thinking": {"values": ["low", "high"]}}) == []
    assert main.boolean_thinking_options("model", {"thinking": {"values": [False]}}) == []
    assert main.boolean_thinking_options("gemma4:12b", {}) == [True, False]
    assert main.boolean_thinking_options("model", {}) == []


@pytest.mark.parametrize("reasoning", [None, True, False])
def test_connector_and_baseline(monkeypatch, reasoning):
    generation.get_llm.cache_clear()
    monkeypatch.setattr(generation, "ChatOllama", lambda **kwargs: kwargs)
    try:
        assert generation.get_llm("local", reasoning)["reasoning"] is reasoning
    finally:
        generation.get_llm.cache_clear()
    point = ScoredPoint(id=1, version=0, score=0.1, payload={
        "page_content": "Evidence", "metadata": {"source": "a.pdf", "page": 0}})
    monkeypatch.setattr(rag, "retrieve", lambda *args, **kwargs: [point])
    def generate(question, context, model, selected_reasoning):
        assert selected_reasoning is reasoning
        return "Evidence [1]"
    monkeypatch.setattr(rag, "generate_answer", generate)
    assert rag.run_rag("question", "sample", "local", workflow="baseline",
                       reasoning=reasoning)["answer"] == "Evidence [1]"


def test_api_respects_model_options(monkeypatch):
    from types import SimpleNamespace
    from fastapi import HTTPException
    monkeypatch.setattr(main, "get_client", lambda: SimpleNamespace(
        collection_exists=lambda name: True))
    monkeypatch.setattr(main, "local_model_names", lambda: ["local", "other"])
    inspected = []

    def info(name):
        inspected.append(name)
        return {"capabilities": ["completion"], "thinking": {"values": [True, False]}}

    monkeypatch.setattr(main, "model_info", info)
    monkeypatch.setattr(main, "run_rag", lambda **kwargs: kwargs)
    request = main.QueryRequest(question="q", collection_name="sample",
                                model="local", reasoning=False)
    assert main.query(request)["reasoning"] is False
    assert inspected == ["local"]

    # FR : Un modèle indisponible ne doit jamais être interrogé.
    # EN : Never inspect an unavailable model.
    with pytest.raises(HTTPException) as error:
        main.query(request.model_copy(update={"model": "remote"}))
    assert error.value.status_code == 400
    assert inspected == ["local"]

    monkeypatch.setattr(main, "model_info", lambda name: {"capabilities": ["completion"]})
    with pytest.raises(HTTPException) as error:
        main.query(request.model_copy(update={"reasoning": True}))
    assert error.value.status_code == 400

    monkeypatch.setattr(main, "model_info", lambda name: {"capabilities": ["embedding"]})
    with pytest.raises(HTTPException) as error:
        main.query(request.model_copy(update={"reasoning": None}))
    assert error.value.status_code == 400


def test_local_model_names_filters_cloud(monkeypatch):
    from types import SimpleNamespace
    response = SimpleNamespace(raise_for_status=lambda: None, json=lambda: {
        "models": [{"name": "local"}, {"name": "cloud", "remote_host": "example"},
                   {"name": "remote", "remote_model": "other"}]})
    monkeypatch.setattr(main.requests, "get", lambda *args, **kwargs: response)
    assert main.local_model_names() == ["local"]


def test_model_list_inspects_all_local_models(monkeypatch):
    monkeypatch.setattr(main, "local_model_names", lambda: ["local", "embedding"])
    def info(name):
        return {"capabilities": ["completion" if name == "local" else "embedding"]}
    monkeypatch.setattr(main, "model_info", info)
    assert main.list_models()["models"] == ["local"]
