"""FR : Pipeline RAG : recherche, contexte numéroté, réponse et sources récupérées.
EN : RAG pipeline: retrieval, numbered context, answer and retrieved sources.
"""
from pathlib import PurePosixPath
from typing import Literal

from qdrant_client.models import ScoredPoint

from .retrieval import retrieve, RetrievalMode
from .generation import generate_answer
from .config import LLM_MODEL
from .answer_status import is_abstention


def build_context(points: list[ScoredPoint]) -> str:
    """FR : Numérote les passages ; convertit les pages en numéros lisibles à partir de un.
    EN : Number passages; convert stored pages to human-readable one-based numbers.
    """
    sections = []

    for i, point in enumerate(points, start=1):
        payload = point.payload or {}
        metadata = payload.get("metadata", {})

        source = PurePosixPath(metadata.get("source", "Unknown").replace("\\", "/")).name
        page = metadata.get("page")
        text = payload.get("page_content", "")

        reference = f"[{i}] Source: {source}"

        if page is not None:
            reference += f" | Page: {page + 1}"

        sections.append(f"{reference}\n{text}")

    return "\n\n".join(sections)


def run_baseline(
    question: str,
    collection_name: str,
    model: str = LLM_MODEL,
    mode: RetrievalMode = "hybrid",
    reasoning: bool | None = None,
) -> dict:

    """FR : Retourne answer et sources ; sans passage, ne sollicite pas le LLM.
    EN : Return answer and sources; skip the LLM when no passage is retrieved.
    """
    points = retrieve(question, collection_name, mode=mode)

    if not points:
        return {
            "answer": "Insufficient evidence.",
            "status": "abstained",
            "workflow": "baseline",
            "steps": ["retrieve", "abstain"],
            "sources": [],
            "retrieval_mode": mode,
        }

    context = build_context(points)

    answer = generate_answer(question, context, model, reasoning)

    return {
        "answer": answer,
        "sources": format_sources(points),
        "status": "abstained" if is_abstention(answer) else "answered",
        "workflow": "baseline",
        "steps": ["retrieve", "generate"],
        "retrieval_mode": mode,
    }


def format_sources(points: list[ScoredPoint]) -> list[dict]:
    """FR : Numérotation cohérente avec le contexte transmis.
    EN : Number sources consistently with the provided context.
    """
    return [
        {
            "reference": i,
            "id": str(point.id),
            "score": point.score,
            "payload": point.payload,
        }
        for i, point in enumerate(points, start=1)
    ]



Workflow = Literal["baseline", "agentic"]


def run_rag(question: str, collection_name: str, model: str = LLM_MODEL,
            mode: RetrievalMode = "hybrid", workflow: Workflow = "agentic",
            reasoning: bool | None = None) -> dict:
    """FR : Le mode de référence reste accessible pour comparer les approches.
    EN : The reference workflow remains available for comparison.
    """
    if workflow == "baseline":
        return run_baseline(question, collection_name, model, mode, reasoning)
    from .agent.graph import run_agent
    return run_agent(question, collection_name, model, mode, reasoning)
