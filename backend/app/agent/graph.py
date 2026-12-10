"""FR : Graphe borné : recherche, pertinence, reformulation ou abstention.
EN : Bounded graph: retrieval, relevance, rewriting or abstention.
"""
from functools import lru_cache
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from qdrant_client.models import ScoredPoint

from ..config import TOP_K, PREFETCH_K
from ..retrieval import RetrievalMode, retrieve
from ..generation import generate_answer
from ..answer_status import is_abstention
from ..rag import build_context, format_sources
from .decisions import grade_evidence, rewrite_question
from .evidence import identifiers, prioritize, merge_points, expand_context

MAX_REWRITES = 1


class RagState(TypedDict):
    question: str
    search_query: str
    collection: str
    model: str
    mode: RetrievalMode
    reasoning: bool | None
    candidates: list[ScoredPoint]
    points: list[ScoredPoint]
    relevant: list[ScoredPoint]
    used: list[ScoredPoint]
    sufficient: bool
    missing: list[str]
    retries: int
    answer: str
    status: str
    steps: list[str]


def retrieve_node(state: RagState) -> dict:
    fresh = retrieve(state["search_query"], state["collection"], top_k=PREFETCH_K, mode=state["mode"])
    # FR : Les preuves précédentes restent disponibles même si une reformulation est moins efficace.
    # EN : Previous evidence remains available even if a rewrite is less effective.
    candidates = merge_points(fresh, state["candidates"], PREFETCH_K * 2)
    ranked = prioritize(state["question"], fresh, TOP_K)
    points = merge_points(state["relevant"], ranked, TOP_K * 2)
    return {"candidates": candidates, "points": points, "steps": state["steps"] + ["retrieve"]}


def grade_node(state: RagState) -> dict:
    points = state["points"]
    if not points:
        return {"sufficient": False, "relevant": state["relevant"], "missing": [], "steps": state["steps"] + ["grade_empty"]}
    grade = grade_evidence(state["question"], build_context(points), state["model"], len(points), state["reasoning"])
    selected = [points[i - 1] for i in grade.relevant]
    relevant = merge_points(selected, state["relevant"], TOP_K * 2)
    return {"sufficient": grade.sufficient, "missing": grade.missing, "relevant": relevant,
            "steps": state["steps"] + ["grade"]}


def route(state: RagState) -> Literal["generate", "rewrite", "abstain"]:
    if state["sufficient"]:
        return "generate"
    if state["retries"] < MAX_REWRITES:
        return "rewrite"
    # FR : Le générateur peut vérifier les preuves retenues malgré un grader négatif.
    # EN : The generator may verify retained evidence despite a negative grade.
    return "generate" if state["relevant"] else "abstain"


def rewrite_node(state: RagState) -> dict:
    # FR : La seconde recherche cible les lacunes identifiées par le grader.
    # EN : The second search targets the gaps identified by the grader.
    revised = rewrite_question(state["question"], state["search_query"], state["model"],
                               state["reasoning"], missing=state["missing"])
    # FR : Une reformulation ne peut pas perdre les identifiants de la question.
    # EN : A rewrite must not drop identifiers from the original question.
    missing_ids = identifiers(state["question"]) - identifiers(revised)
    if missing_ids:
        revised += " " + " ".join(sorted(missing_ids))
    return {"search_query": revised, "retries": state["retries"] + 1,
            "steps": state["steps"] + ["rewrite"]}


def generate_node(state: RagState) -> dict:
    evidence = expand_context(state["relevant"], state["candidates"], TOP_K * 2)
    answer = generate_answer(state["question"], build_context(evidence), state["model"], state["reasoning"])
    status = "abstained" if is_abstention(answer) else "answered"
    return {"answer": answer, "status": status, "used": evidence,
            "steps": state["steps"] + ["generate"]}


def after_generation(state: RagState) -> Literal["rewrite", "end"]:
    # FR : La génération peut révéler un manque non détecté par le grader.
    # EN : Generation may reveal an evidence gap missed by the grader.
    if state["status"] == "abstained" and state["retries"] < MAX_REWRITES:
        return "rewrite"
    return "end"


def abstain_node(state: RagState) -> dict:
    return {"answer": "Insufficient evidence.", "status": "abstained", "used": [],
            "steps": state["steps"] + ["abstain"]}


@lru_cache(maxsize=1)
def get_graph():
    graph = StateGraph(RagState)
    for name, node in (("retrieve", retrieve_node), ("grade", grade_node),
                       ("rewrite", rewrite_node), ("generate", generate_node), ("abstain", abstain_node)):
        graph.add_node(name, node)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "grade")
    graph.add_conditional_edges("grade", route)
    graph.add_edge("rewrite", "retrieve")
    graph.add_conditional_edges("generate", after_generation, {"rewrite": "rewrite", "end": END})
    graph.add_edge("abstain", END)
    return graph.compile()


def run_agent(question: str, collection: str, model: str, mode: RetrievalMode,
              reasoning: bool | None = None) -> dict:
    result = get_graph().invoke({
        "question": question, "search_query": question, "collection": collection,
        "model": model, "mode": mode, "reasoning": reasoning, "candidates": [], "points": [], "relevant": [], "used": [], "sufficient": False,
        "missing": [], "retries": 0, "answer": "", "status": "", "steps": [],
    }, config={"recursion_limit": 12})
    return {"answer": result["answer"], "sources": format_sources(result["used"]),
            "retrieval_mode": mode, "workflow": "agentic", "status": result["status"],
            "steps": result["steps"], "rewrites": result["retries"],
            "search_query": result["search_query"]}
