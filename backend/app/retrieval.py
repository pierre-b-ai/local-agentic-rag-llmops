"""FR : Recherche dense, lexicale BM25 et fusion native Qdrant.
EN : Dense retrieval, lexical BM25 and native Qdrant fusion.
"""
from typing import Literal
from qdrant_client import models
from .config import TOP_K, PREFETCH_K, RRF_K
from .vector_store import get_client

RetrievalMode = Literal["dense", "bm25", "hybrid"]


def embed_query(question: str) -> list[float]:
    # FR : Import différé pour les tests sans modèle et le mode BM25 seul.
    # EN : Lazy import for model-free tests and BM25-only mode.
    from .embeddings import embed_query as encode
    return encode(question)


def retrieve(question: str, collection_name: str, top_k: int = TOP_K,
             mode: RetrievalMode = "hybrid") -> list[models.ScoredPoint]:
    """FR : Les scores dépendent du mode ; RRF combine les rangs, pas les scores.
    EN : Scores depend on mode; RRF combines ranks, not raw scores.
    """
    if not question.strip() or top_k < 1:
        raise ValueError("A nonempty question and positive top_k are required.")
    if mode not in ("dense", "bm25", "hybrid"):
        raise ValueError("Unknown retrieval mode.")
    args = dict(collection_name=collection_name, limit=top_k,
                with_payload=True, with_vectors=False)
    if mode == "dense":
        return get_client().query_points(query=embed_query(question), **args).points
    text = models.TextQuery(text=question)
    if mode == "bm25":
        return get_client().query_points(query=text, using="page_content", **args).points
    # FR : Deux listes de candidats, fusionnées dans Qdrant en une seule requête.
    # EN : Two candidate lists fused inside Qdrant in a single request.
    candidate_limit = max(PREFETCH_K, top_k)
    return get_client().query_points(
        prefetch=[
            models.Prefetch(query=embed_query(question), limit=candidate_limit),
            models.Prefetch(query=text, using="page_content", limit=candidate_limit),
        ],
        query=models.RrfQuery(rrf=models.Rrf(k=RRF_K)), **args,
    ).points
