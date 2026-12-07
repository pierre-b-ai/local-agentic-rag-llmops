"""FR : Graphe borné : recherche, pertinence, reformulation ou abstention.
EN : Bounded graph: retrieval, relevance, rewriting or abstention.
"""
from functools import lru_cache
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from qdrant_client.models import ScoredPoint

from ..config import TOP_K
from ..retrieval import RetrievalMode, retrieve
from ..generation import generate_answer
from ..rag import build_context, format_sources
from .decisions import grade_evidence, rewrite_question

MAX_REWRITES = 1


class RagState(TypedDict):
    question: str
    search_query: str
    collection: str
    model: str
    mode: RetrievalMode
    points: list[ScoredPoint]
    relevant: list[ScoredPoint]
    sufficient: bool
    retries: int
    answer: str
    status: str
    steps: list[str]


def retrieve_node(state: RagState) -> dict:
    fresh = retrieve(state["search_query"], state["collection"], mode=state["mode"])
    # FR : Conserve les preuves précédentes, sans doublons et avec budget borné.
    # EN : Retain previous evidence, deduplicated and bounded.
    points = list({str(p.id): p for p in fresh + state["relevant"]}.values())[:TOP_K * 2]
    return {"points": points, "steps": state["steps"] + ["retrieve"]}


def grade_node(state: RagState) -> dict:
    points = state["points"]
    if not points:
        return {"sufficient": False, "relevant": [], "steps": state["steps"] + ["grade_empty"]}
    grade = grade_evidence(state["question"], build_context(points), state["model"], len(points))
    return {"sufficient": grade.sufficient, "relevant": [points[i - 1] for i in grade.relevant],
            "steps": state["steps"] + ["grade"]}


def route(state: RagState) -> Literal["generate", "rewrite", "abstain"]:
    if state["sufficient"]:
        return "generate"
    return "rewrite" if state["retries"] < MAX_REWRITES else "abstain"


def rewrite_node(state: RagState) -> dict:
    revised = rewrite_question(state["question"], state["search_query"], state["model"])
    return {"search_query": revised, "retries": state["retries"] + 1,
            "steps": state["steps"] + ["rewrite"]}


def generate_node(state: RagState) -> dict:
    answer = generate_answer(state["question"], build_context(state["relevant"]), state["model"])
    status = "abstained" if answer.strip().casefold() == "insufficient evidence." else "answered"
    return {"answer": answer, "status": status, "steps": state["steps"] + ["generate"]}


def abstain_node(state: RagState) -> dict:
    return {"answer": "Insufficient evidence.", "status": "abstained",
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
    graph.add_edge("generate", END)
    graph.add_edge("abstain", END)
    return graph.compile()


def run_agent(question: str, collection: str, model: str, mode: RetrievalMode) -> dict:
    result = get_graph().invoke({
        "question": question, "search_query": question, "collection": collection,
        "model": model, "mode": mode, "points": [], "relevant": [], "sufficient": False,
        "retries": 0, "answer": "", "status": "", "steps": [],
    }, config={"recursion_limit": 12})
    return {"answer": result["answer"], "sources": format_sources(result["relevant"]),
            "retrieval_mode": mode, "workflow": "agentic", "status": result["status"],
            "steps": result["steps"], "rewrites": result["retries"],
            "search_query": result["search_query"]}
