"""FR : Tests génériques, sans corpus ni modèle.
EN : Generic tests, without a corpus or model.
"""
from qdrant_client.models import ScoredPoint
from app.agent.evidence import identifiers, prioritize, expand_context


def point(n, text, offset=0, source="a.pdf", page=0):
    return ScoredPoint(id=n, version=0, score=1 / n, payload={
        "page_content": text,
        "metadata": {"source": source, "page": page, "start_index": offset},
    })


def test_exact_identifier_priority_is_not_a_filter():
    other = point(1, "Order ORDER-12-ABC")
    exact = point(2, "Order ORDER-1-ABC")
    unrelated = point(3, "General order procedure")
    points = [other, exact, unrelated]
    assert identifiers("Check ORDER-1-ABC.") == {"order-1-abc"}
    assert [p.id for p in prioritize("Check ORDER-1-ABC.", points, 3)] == [2, 1, 3]
    assert prioritize("General procedure", points, 2) == points[:2]


def test_neighbors_stay_on_same_page_and_source():
    anchor = point(1, "Header", 400)
    before = point(2, "Previous", 0)
    after = point(3, "Value", 825)
    other_page = point(4, "Other page", 825, page=1)
    other_source = point(5, "Other source", 825, source="b.pdf")
    far = point(6, "Far away", 1600)
    assert [p.id for p in expand_context([anchor], [far, after, before, other_page, other_source], 3)] == [1, 2, 3]
    assert expand_context([anchor], [before, after], 1) == [anchor]
