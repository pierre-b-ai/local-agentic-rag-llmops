"""FR : Pipeline dense : recherche, contexte numéroté, réponse et sources récupérées.
EN : Dense pipeline: retrieval, numbered context, answer and retrieved sources.
"""
from pathlib import Path

from qdrant_client.models import ScoredPoint

from .retrieval import retrieve
from .generation import generate_answer
from .config import LLM_MODEL


def build_context(points: list[ScoredPoint]) -> str:
    """FR : Numérote les passages ; convertit les pages en numéros lisibles à partir de un.
    EN : Number passages; convert stored pages to human-readable one-based numbers.
    """
    sections = []

    for i, point in enumerate(points, start=1):
        payload = point.payload or {}
        metadata = payload.get("metadata", {})

        source = Path(metadata.get("source", "Unknown")).name
        page = metadata.get("page")
        text = payload.get("page_content", "")

        reference = f"[{i}] Source: {source}"

        if page is not None:
            reference += f" | Page: {page + 1}"

        sections.append(f"{reference}\n{text}")

    return "\n\n".join(sections)


def run_rag(
    question: str,
    collection_name: str,
    model: str = LLM_MODEL,
) -> dict:

    """FR : Retourne answer et sources ; sans passage, ne sollicite pas le LLM.
    EN : Return answer and sources; skip the LLM when no passage is retrieved.
    """
    points = retrieve(question, collection_name)

    if not points:
        return {
            "answer": "Aucun passage documentaire trouvé.",
            "sources": [],
        }

    context = build_context(points)

    answer = generate_answer(question, context, model)

    sources = [
        {
            "reference": i,
            "id": str(point.id),
            "score": point.score,
            "payload": point.payload,
        }
        for i, point in enumerate(points, start=1)
    ]

    return {
        "answer": answer,
        "sources": sources,
    }
