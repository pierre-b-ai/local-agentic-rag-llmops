"""FR : Découpage en caractères avec chevauchement et position source.
EN : Character-based splitting with overlap and source offsets.
"""
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import CHUNK_SIZE, CHUNK_OVERLAP


# FR : DÉCOUPAGE DES DOCUMENTS EN CHUNKS
# EN : SPLITTING DOCUMENTS INTO CHUNKS

def split_documents(documents: list[Document]) -> list[Document]:

    """FR : Retourne les chunks avec métadonnées et position ; tailles en caractères.
    EN : Return chunks with metadata and offsets; sizes are in characters.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        add_start_index=True
    )

    return splitter.split_documents(documents)
