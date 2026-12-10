"""FR : API locale ; la santé du processus ne garantit pas celle des services.
EN : Local API; process health does not guarantee service health.
"""
import requests

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .rag import run_rag, Workflow
from .retrieval import RetrievalMode
from .vector_store import get_client
from .config import OLLAMA_URL, LLM_MODEL


app = FastAPI(
    title="Local Agentic RAG API",
    version="0.3.0",
)


class QueryRequest(BaseModel):
    question: str = Field(min_length=1)
    collection_name: str = Field(min_length=1)
    model: str = LLM_MODEL
    mode: RetrievalMode = "hybrid"
    workflow: Workflow = "agentic"
    reasoning: bool | None = Field(default=None, strict=True)


@app.get("/health")
def health():
    """FR : Vérifie uniquement la disponibilité du processus API.
    EN : Check API process availability only.
    """
    return {"status": "ok"}


@app.get("/collections")
def list_collections():
    """FR : Retourne les noms des collections disponibles dans Qdrant.
    EN : Return names of collections available in Qdrant.
    """
    collections = get_client().get_collections()

    return {
        "collections": [
            collection.name
            for collection in collections.collections
        ]
    }


def boolean_thinking_options(name: str, info: dict) -> list[bool]:
    """FR : Détecte les commandes booléennes réellement annoncées par Ollama.
    EN : Detect boolean controls advertised by Ollama.
    """
    thinking = info.get("thinking")
    if isinstance(thinking, dict) and isinstance(thinking.get("values"), list):
        values = thinking["values"]
        # FR : Un modèle sans thinking n'a pas besoin de réglage explicite.
        # EN : A model without thinking does not need explicit controls.
        if values == [False]:
            return []
        return [v for v in values if type(v) is bool]
    # FR : Compatibilité ancienne API, uniquement pour le modèle testé localement.
    # EN : Legacy API compatibility, only for the locally tested model.
    return [True, False] if name == "gemma4:12b" else []


def local_model_names() -> list[str]:
    """FR : Liste les modèles locaux sans charger leurs métadonnées.
    EN : List local models without fetching their metadata.
    """
    response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=10)
    response.raise_for_status()
    return [
        item["name"] for item in response.json()["models"]
        if not item.get("remote_host") and not item.get("remote_model")
    ]


def model_info(name: str) -> dict:
    """FR : Lit les capacités d'un seul modèle.
    EN : Read the capabilities of a single model.
    """
    response = requests.post(
        f"{OLLAMA_URL}/api/show", json={"model": name}, timeout=10,
    )
    response.raise_for_status()
    return response.json()


@app.get("/models")
def list_models():
    """FR : Le menu nécessite les capacités de tous les modèles locaux.
    EN : The selector needs capabilities of all local models.
    """
    try:
        models = []
        thinking_options = {}
        for name in local_model_names():
            info = model_info(name)
            if "completion" in info.get("capabilities", []):
                models.append(name)
                thinking_options[name] = boolean_thinking_options(name, info)
        return {
            "models": sorted(models),
            "default": LLM_MODEL,
            "thinking_options": thinking_options,
        }
    except requests.RequestException:
        raise HTTPException(status_code=503, detail="Ollama unavailable")


def validate_model(name: str, reasoning: bool | None) -> None:
    """FR : Valide uniquement le modèle demandé, sans cache obsolète.
    EN : Validate only the requested model, without a stale cache.
    """
    try:
        # FR : Vérifie sa présence locale avant de demander ses capacités.
        # EN : Verify local presence before requesting model capabilities.
        if name not in local_model_names():
            raise HTTPException(status_code=400, detail="Invalid or unavailable model")
        info = model_info(name)
        if "completion" not in info.get("capabilities", []):
            raise HTTPException(status_code=400, detail="Invalid or unavailable model")
        if reasoning is not None and reasoning not in boolean_thinking_options(name, info):
            raise HTTPException(
                status_code=400,
                detail="This model does not advertise the requested thinking setting.",
            )
    except requests.RequestException:
        raise HTTPException(status_code=503, detail="Ollama unavailable")


@app.post("/query")
def query(request: QueryRequest):

    """FR : Valide collection et modèle avant de retourner réponse et sources.
    EN : Validate collection and model before returning the answer and sources.
    """
    if not get_client().collection_exists(
        request.collection_name
    ):
        raise HTTPException(
            status_code=404,
            detail="Collection not found",
        )

    validate_model(request.model, request.reasoning)

    return run_rag(
        question=request.question,
        collection_name=request.collection_name,
        model=request.model,
        mode=request.mode,
        workflow=request.workflow,
        reasoning=request.reasoning,
    )
