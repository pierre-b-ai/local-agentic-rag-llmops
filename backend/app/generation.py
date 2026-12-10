"""FR : Chaîne prompt, Ollama local et extraction du texte ; quatre modèles en cache.
EN : Prompt, local Ollama and text parsing chain; four cached models.
"""
from functools import lru_cache

from langchain_ollama import ChatOllama
from langchain_core.output_parsers import StrOutputParser

from .config import (
    OLLAMA_URL,
    LLM_MODEL,
    LLM_TEMPERATURE,
    LLM_CONTEXT_SIZE,
)
from .prompts import RAG_PROMPT


@lru_cache(maxsize=4)
def get_llm(model: str = LLM_MODEL, reasoning: bool | None = None) -> ChatOllama:
    """FR : Retourne un connecteur local pour le nom de modèle demandé.
    EN : Return a local connector for the requested model name.
    """
    return ChatOllama(
        base_url=OLLAMA_URL,
        model=model,
        temperature=LLM_TEMPERATURE,
        num_ctx=LLM_CONTEXT_SIZE,
        reasoning=reasoning,
    )


def generate_answer(
    question: str,
    context: str,
    model: str = LLM_MODEL,
    reasoning: bool | None = None,
) -> str:

    """FR : Injecte question et contexte dans le prompt et retourne le texte généré.
    EN : Inject question and context into the prompt and return generated text.
    """
    llm = get_llm(model, reasoning)

    chain = RAG_PROMPT | llm | StrOutputParser()

    return chain.invoke({
        "context": context,
        "question": question,
    })
