"""FR : Garde-fous de synchronisation.
EN : Synchronization safeguards.
"""
from unittest.mock import Mock
import pytest
from app import ingestion


def test_empty_corpus_preserved(monkeypatch, tmp_path):
    monkeypatch.setattr(ingestion, "DATA_DIR", tmp_path)
    (tmp_path / "sample").mkdir()
    ensure = Mock()
    monkeypatch.setattr(ingestion, "ensure_collection", ensure)
    with pytest.raises(ValueError, match="Empty corpus"):
        ingestion.ingest_corpus("sample", prune=True)
    ensure.assert_not_called()


def test_prune_only_after_success(monkeypatch, tmp_path):
    monkeypatch.setattr(ingestion, "DATA_DIR", tmp_path)
    path = tmp_path / "sample"
    path.mkdir()
    (path / "a.txt").write_text("A useful document.", encoding="utf-8")
    monkeypatch.setattr(ingestion, "ensure_collection", Mock())
    monkeypatch.setattr(ingestion, "existing_ids", lambda _: {"old"})
    monkeypatch.setattr(ingestion, "embed_documents", lambda chunks: [[0.1] * 384 for _ in chunks])
    monkeypatch.setattr(ingestion, "index_points", Mock(side_effect=RuntimeError("failed")))
    prune = Mock()
    monkeypatch.setattr(ingestion, "prune_points", prune)
    with pytest.raises(ValueError, match="obsolete"):
        ingestion.ingest_corpus("sample")
    with pytest.raises(RuntimeError, match="failed"):
        ingestion.ingest_corpus("sample", prune=True)
    prune.assert_not_called()
