"""FR : Vecteurs normalisés de dimension 384 ; modèle CPU mis en cache.
EN : Normalized 384-dimensional vectors; cached CPU model.
"""
from functools import lru_cache

from app.config import EMBEDDING_MODEL, EMBEDDING_DEVICE

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document


# FR : INITIALISATION DU MODÈLE D'EMBEDDINGS
# EN : EMBEDDING MODEL INITIALIZATION

@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:

    """FR : Retourne le modèle local partagé ; aucun téléchargement autorisé.
    EN : Return the shared local model; downloads are disabled.
    """
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={
            "device": EMBEDDING_DEVICE,
            "local_files_only": True
        },
        encode_kwargs={
            "normalize_embeddings": True
        }
    )


# FR : VECTORISATION DES CHUNKS DOCUMENTAIRES
# EN : DOCUMENT CHUNK EMBEDDING

def embed_documents(chunks: list[Document]) -> list[list[float]]:

    """FR : Retourne un vecteur par chunk, dans le même ordre.
    EN : Return one vector per chunk, preserving order.
    """
    embeddings = get_embeddings()

    texts = [chunk.page_content for chunk in chunks]

    return embeddings.embed_documents(texts)


# FR : VECTORISATION DE LA QUESTION UTILISATEUR
# EN : USER QUESTION EMBEDDING

def embed_query(question: str) -> list[float]:

    """FR : Encode la question dans le même espace que les documents.
    EN : Encode the question in the same space as the documents.
    """
    embeddings = get_embeddings()

    return embeddings.embed_query(question)
