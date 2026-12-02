"""FR : Recherche cosinus des huit meilleurs passages par défaut ; scores non probabilistes.
EN : Cosine retrieval of the top eight passages by default; scores are not probabilities.
"""
from qdrant_client.models import ScoredPoint

from .config import TOP_K
from .embeddings import embed_query
from .vector_store import get_client


def retrieve(
    question: str,
    collection_name: str,
    top_k: int = TOP_K,
) -> list[ScoredPoint]:

    """FR : Retourne les points classés avec payload, sans vecteurs, limités à top_k.
    EN : Return ranked points with payload, without vectors, limited to top_k.
    """
    query_vector = embed_query(question)

    client = get_client()

    response = client.query_points(
        collection_name=collection_name,
        query=query_vector,
        limit=top_k,
        with_payload=True,
        with_vectors=False,
    )

    return response.points
