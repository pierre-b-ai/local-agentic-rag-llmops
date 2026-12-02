"""FR : Extraction PDF par page et lecture UTF-8 ; aucune reconnaissance OCR.
EN : Per-page PDF extraction and UTF-8 loading; no OCR.
"""
from pathlib import Path
from pypdf import PdfReader
from langchain_core.documents import Document


# FR : CHARGEMENT DES PDF
# EN : PDF LOADING

def load_pdf(file_path: Path) -> list[Document]:

    """FR : Retourne les pages non vides avec numéros de page à partir de zéro.
    EN : Return nonempty pages with zero-based page numbers.
    """
    reader = PdfReader(file_path)

    documents = []

    for i, page in enumerate(reader.pages):

        text = page.extract_text() or ""

        if text.strip():

            documents.append(
                Document(
                    page_content=text, 
                    metadata={
                        "source": str(file_path),
                        "page": i,
                        "total_pages": len(reader.pages)
                    }
                )
            )

    return documents


# FR : CHARGEMENT DES FICHIERS TXT ET MARKDOWN
# EN : TEXT AND MARKDOWN LOADING

def load_text(file_path: Path) -> list[Document]:

    """FR : Retourne un document UTF-8 ou une liste vide ; page non applicable.
    EN : Return one UTF-8 document or an empty list; page is not applicable.
    """
    text = file_path.read_text(encoding="utf-8")

    if not text.strip():
        return []

    return [
        Document(
            page_content=text,
            metadata={
                "source": str(file_path),
                "page": None
            }
        )
    ]


# FR : SÉLECTION DU CHARGEUR SELON LE FORMAT
# EN : SELECT LOADER BY FILE FORMAT

def load_document(file_path: Path) -> list[Document]:

    """FR : Choisit le lecteur selon le suffixe ; rejette les formats inconnus.
    EN : Choose the reader by suffix; reject unknown formats.
    """
    extension = file_path.suffix.lower()

    if extension == ".pdf":
        return load_pdf(file_path)

    if extension in {".txt", ".md"}:
        return load_text(file_path)

    raise ValueError(f"Unsupported format: {extension}")


# FR : CHARGEMENT D'UN CORPUS COMPLET
# EN : LOAD A COMPLETE CORPUS

def load_corpus(corpus_path: Path) -> list[Document]:

    """FR : Parcourt récursivement le dossier et conserve les PDF, TXT et Markdown.
    EN : Recursively scan the directory and load PDF, TXT and Markdown files.
    """
    if not corpus_path.is_dir():
        raise NotADirectoryError(corpus_path)

    documents = []

    for file_path in sorted(corpus_path.rglob("*")):

        if file_path.is_file() and file_path.suffix.lower() in {
            ".pdf", ".txt", ".md"
        }:

            documents.extend(load_document(file_path))

    return documents
