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

    # FR : Lots bornés pour limiter la taille des requêtes.
    # EN : Bounded batches to limit request size.
    for start in range(0, len(points), 128):
        client.upsert(collection_name=collection_name, points=points[start:start + 128], wait=True)


def ensure_text_index(collection_name: str) -> None:
    """FR : Active BM25 sur le texte existant, sans recalculer les vecteurs.
    EN : Enable BM25 on existing payload text without re-embedding.
    """
    client = get_client()
    schema = client.get_collection(collection_name).payload_schema
    existing = schema.get("page_content")
    if existing:
        params = existing.params
        if isinstance(params, models.TextIndexParams) and (params.scoring is True or isinstance(params.scoring, models.TextScoringParams)):
            return
        raise ValueError("Existing page_content index is incompatible; review it before migration.")
    client.create_payload_index(
        collection_name=collection_name,
        field_name="page_content",
        field_schema=models.TextIndexParams(
            type=models.TextIndexType.TEXT, tokenizer=models.TokenizerType.WORD,
            lowercase=True, scoring=True,
        ),
        wait=True,
    )


def existing_ids(collection_name: str) -> set[str]:
    """FR : Parcourt tous les points sans transférer leurs vecteurs.
    EN : Scroll all points without transferring their vectors.
    """
    ids = set()
    offset = None
    while True:
        points, offset = get_client().scroll(
            collection_name=collection_name, limit=256, offset=offset,
            with_payload=False, with_vectors=False,
        )
        ids.update(str(point.id) for point in points)
        if offset is None:
            return ids


def prune_points(collection_name: str, ids: set[str]) -> None:
    """FR : Supprime uniquement les identifiants obsolètes explicitement calculés.
    EN : Delete only explicitly computed obsolete point IDs.
    """
    ordered = sorted(ids)
    for start in range(0, len(ordered), 128):
        get_client().delete(collection_name=collection_name,
                            points_selector=models.PointIdsList(points=[int(i) if i.isdecimal() else i for i in ordered[start:start + 128]]),
                            wait=True)
