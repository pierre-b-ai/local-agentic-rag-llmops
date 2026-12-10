"""FR : Sélection déterministe des candidats et extension locale du contexte.
EN : Deterministic candidate selection and local context expansion.
"""
import re
from qdrant_client.models import ScoredPoint
from ..config import CHUNK_SIZE

# FR : Identifiants structurés avec lettres, chiffres et séparateurs ; aucun préfixe métier.
# EN : Structured identifiers with letters, digits and separators; no domain-specific prefix.
_IDENTIFIER = re.compile(r"(?<![\w-])[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)+(?![\w-])")


def identifiers(text: str) -> set[str]:
    return {m.casefold() for m in _IDENTIFIER.findall(text)
            if any(c.isalpha() for c in m) and any(c.isdigit() for c in m)}


def prioritize(question: str, points: list[ScoredPoint], limit: int) -> list[ScoredPoint]:
    """FR : Priorise les identifiants complets, sans exclure les autres passages.
    EN : Prioritize complete identifiers without excluding other passages.
    """
    required = identifiers(question)
    if not required:
        return points[:limit]

    def count(point):
        payload = point.payload or {}
        text = payload.get("page_content", "")
        return len(required & identifiers(text))

    # FR : Tri stable : les scores Qdrant restent inchangés.
    # EN : Stable sort: Qdrant scores remain unchanged.
    return sorted(points, key=count, reverse=True)[:limit]


def merge_points(first: list[ScoredPoint], second: list[ScoredPoint], limit: int) -> list[ScoredPoint]:
    # FR : Le premier passage et son score d'origine sont conservés.
    # EN : Preserve the first passage and its original retrieval score.
    result = {}
    for point in first + second:
        result.setdefault(str(point.id), point)
    return list(result.values())[:limit]


def location(point: ScoredPoint):
    metadata = (point.payload or {}).get("metadata", {})
    offset = metadata.get("start_index")
    source = metadata.get("source")
    if not source or not isinstance(offset, int) or offset < 0:
        return None
    return source, metadata.get("page"), offset


def expand_context(selected: list[ScoredPoint], candidates: list[ScoredPoint],
                   limit: int) -> list[ScoredPoint]:
    """FR : Ajoute les voisins immédiats déjà récupérés, sur la même page/source.
    EN : Add already-retrieved immediate neighbors from the same page/source.
    """
    neighbors = []
    for anchor in selected:
        loc = location(anchor)
        if loc is None:
            continue
        source, page, offset = loc
        before, after = [], []
        for point in candidates:
            other = location(point)
            if other is None or other[:2] != (source, page):
                continue
            delta = other[2] - offset
            if -CHUNK_SIZE <= delta < 0:
                before.append((abs(delta), point))
            elif 0 < delta <= CHUNK_SIZE:
                after.append((delta, point))
        for side in (before, after):
            if side:
                neighbors.append(min(side, key=lambda item: item[0])[1])
    return merge_points(selected, neighbors, limit)
