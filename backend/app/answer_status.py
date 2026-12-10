"""FR : Reconnaissance d'une abstention explicite sans juger le fond.
EN : Recognize explicit abstentions without judging factual content.
"""
import re
import unicodedata


def is_abstention(answer: str) -> bool:
    # FR : Accepte la ponctuation facultative et le préfixe de réponse, pas une réponse partielle.
    # EN : Accept optional punctuation and answer prefix, not a partial answer.
    text = unicodedata.normalize("NFKC", answer).strip()
    return bool(re.fullmatch(r"(?:answer\s*:\s*)?insufficient evidence[.!]?", text, re.I))
