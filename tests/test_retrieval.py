"""FR : Vérifie le contrat des requêtes sans réseau ni modèle.
EN : Verify query contracts without network or model.
"""
from unittest.mock import Mock
import pytest
from app import retrieval


@pytest.mark.parametrize("mode", ["dense", "bm25", "hybrid"])
def test_retrieval_contract(monkeypatch, mode):
    client = Mock()
    client.query_points.return_value.points = ["point"]
    encoder = Mock(return_value=[0.1] * 384)
    monkeypatch.setattr(retrieval, "get_client", lambda: client)
    monkeypatch.setattr(retrieval, "embed_query", encoder)
    assert retrieval.retrieve("P-101", "industrial", mode=mode) == ["point"]
    kwargs = client.query_points.call_args.kwargs
    assert kwargs["limit"] == 8
    assert kwargs["with_vectors"] is False
    if mode == "bm25":
        encoder.assert_not_called()
        assert kwargs["using"] == "page_content"
    elif mode == "hybrid":
        assert kwargs["query"].rrf.k == 60
        assert kwargs["prefetch"][1].using == "page_content"
        assert len(kwargs["prefetch"]) == 2


def test_invalid_question():
    with pytest.raises(ValueError):
        retrieval.retrieve(" ", "industrial")
