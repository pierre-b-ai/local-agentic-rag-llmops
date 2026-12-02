"""FR : Stockage Qdrant ; identifiants liés au chemin, à la page et à la position.
EN : Qdrant storage; identifiers depend on path, page and offset.
"""
from functools import lru_cache
from uuid import uuid5, NAMESPACE_URL

from qdrant_client import QdrantClient, models
from langchain_core.documents import Document

from app.config import QDRANT_URL, EMBEDDING_DIMENSION


# FR : CONNEXION À QDRANT
# EN : QDRANT CONNECTION

@lru_cache(maxsize=1)
def get_client() -> QdrantClient:

    """FR : Réutilise le client Qdrant ; sa création peut vérifier la version du serveur.
    EN : Reuse the Qdrant client; construction may check the server version.
    """
    return QdrantClient(url=QDRANT_URL)


# FR : CRÉATION D'UNE COLLECTION
# EN : COLLECTION CREATION

def ensure_collection(collection_name: str) -> None:

    """FR : Crée seulement les collections absentes, avec distance cosinus.
    EN : Create only missing collections, using cosine distance.
    """
    client = get_client()

    if not client.collection_exists(collection_name):

        client.create_collection(
            collection_name=collection_name,
            vectors_config=models.VectorParams(
                size=EMBEDDING_DIMENSION,
                distance=models.Distance.COSINE
            )
        )


# FR : GÉNÉRATION D'UN IDENTIFIANT UNIQUE ET DÉTERMINISTE
# EN : GENERATE A UNIQUE DETERMINISTIC IDENTIFIER

def generate_point_id(chunk: Document) -> str:

    """FR : Calcule un UUID stable tant que chemin, page et position sont identiques.
    EN : Compute a stable UUID while path, page and offset remain identical.
    """
    source = chunk.metadata["source"]
    page = chunk.metadata.get("page")
    start_index = chunk.metadata.get("start_index", 0)

    key = f"{source}:{page}:{start_index}"

    return str(uuid5(NAMESPACE_URL, key))


# FR : INDEXATION DES CHUNKS ET DE LEURS VECTEURS
# EN : INDEX CHUNKS AND THEIR VECTORS

def index_points(
    collection_name: str,
    chunks: list[Document],
    vectors: list[list[float]]
) -> None:

    """FR : Associe strictement chunks et vecteurs ; attend la fin de leur insertion.
    EN : Pair chunks and vectors strictly; wait until their upsert completes.
    """
    client = get_client()

    points = [
        models.PointStruct(
            id=generate_point_id(chunk),
            vector=vector,
            payload={
                "page_content": chunk.page_content,
                "metadata": chunk.metadata
            }
        )
        for chunk, vector in zip(chunks, vectors, strict=True)
    ]

    client.upsert(
        collection_name=collection_name,
        points=points,
        wait=True
    )
