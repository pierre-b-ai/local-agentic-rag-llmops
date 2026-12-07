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


@app.get("/models")
def list_models():
    """FR : Filtre les modèles cloud et les modèles sans capacité de génération.
    EN : Filter out cloud models and models without completion capability.
    """
    try:
        response = requests.get(
            f"{OLLAMA_URL}/api/tags",
            timeout=10,
        )
        response.raise_for_status()

        models = []

        for item in response.json()["models"]:

            if item.get("remote_host") or item.get("remote_model"):
                continue

            name = item["name"]

            details = requests.post(
                f"{OLLAMA_URL}/api/show",
                json={"model": name},
                timeout=10,
            )
            details.raise_for_status()

            if "completion" in details.json().get("capabilities", []):
                models.append(name)

        return {
            "models": sorted(models),
            "default": LLM_MODEL,
        }

    except requests.RequestException:
        raise HTTPException(
            status_code=503,
            detail="Ollama unavailable",
        )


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

    if request.model not in list_models()["models"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid or unavailable model",
        )

    return run_rag(
        question=request.question,
        collection_name=request.collection_name,
        model=request.model,
        mode=request.mode,
        workflow=request.workflow,
    )
