"""FR : Indexation des corpus ; ne supprime pas les anciens points devenus obsolètes.
EN : Corpus indexing; does not delete obsolete existing points.
"""
from app.config import DATA_DIR
from app.loaders import load_corpus
from app.chunking import split_documents
from app.embeddings import embed_documents
from app.vector_store import ensure_collection, index_points


# FR : PIPELINE D'INGESTION D'UN CORPUS
# EN : CORPUS INGESTION PIPELINE

def ingest_corpus(corpus_name: str) -> None:

    """FR : Charge le dossier nommé puis indexe les chunks ; écrit dans Qdrant.
    EN : Load the named directory and index its chunks; writes to Qdrant.
    """
    corpus_path = DATA_DIR / corpus_name

    print(f"\n--- INGESTION: {corpus_name} ---")

    # FR : 1. Chargement des documents
    # EN : 1. Load documents
    documents = load_corpus(corpus_path)
    print(f"Documents chargés : {len(documents)}")

    # FR : 2. Découpage en chunks
    # EN : 2. Split into chunks
    chunks = split_documents(documents)
    print(f"Chunks générés : {len(chunks)}")

    # FR : Vérification que le corpus contient du texte exploitable
    # EN : Check that the corpus contains usable text
    if not chunks:
        print("Aucun contenu à indexer.")
        return

    # FR : 3. Génération des embeddings
    # EN : 3. Generate embeddings
    vectors = embed_documents(chunks)
    print(f"Vecteurs générés : {len(vectors)}")

    # FR : 4. Création de la collection Qdrant
    # EN : 4. Create the Qdrant collection
    ensure_collection(corpus_name)

    # FR : 5. Indexation des points
    # EN : 5. Index points
    index_points(corpus_name, chunks, vectors)

    print("Indexation terminée.")


# FR : POINT D'ENTRÉE DU SCRIPT
# EN : SCRIPT ENTRY POINT

def ingest_all_corpora() -> None:
    """FR : Indexe chaque sous-dossier de données dans sa propre collection.
    EN : Index each data subdirectory in its own collection.
    """
    corpus_paths = sorted(DATA_DIR.iterdir())

    for corpus_path in corpus_paths:
        if corpus_path.is_dir():
            ingest_corpus(corpus_path.name)



if __name__ == "__main__":
    ingest_all_corpora()
