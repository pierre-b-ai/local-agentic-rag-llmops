"""FR : Migration BM25 et synchronisation documentaire explicite, par corpus.
EN : BM25 migration and explicit per-corpus document synchronization.
"""
import argparse
from pathlib import Path
from .config import DATA_DIR
from .loaders import load_corpus
from .chunking import split_documents
from .vector_store import (ensure_collection, ensure_text_index, existing_ids,
                           generate_point_id, index_points, prune_points)


def embed_documents(chunks):
    from .embeddings import embed_documents as encode
    return encode(chunks)


def corpus_directory(name: str) -> Path:
    """FR : Limite l'ingestion aux sous-dossiers immédiats de data.
    EN : Restrict ingestion to immediate subdirectories of data.
    """
    path = DATA_DIR / name
    if not path.is_dir() or path.resolve().parent != DATA_DIR.resolve() or name != path.name:
        raise ValueError(f"Unknown corpus: {name}")
    return path


def ingest_corpus(corpus_name: str, *, prune: bool = False) -> None:
    """FR : Charge tout avant d'écrire ; ne supprime qu'après insertion réussie.
    EN : Load everything before writing; delete only after a successful upsert.
    """
    path = corpus_directory(corpus_name)
    chunks = split_documents(load_corpus(path))
    if not chunks:
        raise ValueError("Empty corpus: existing points have been left untouched.")
    # FR : Identifiants portables entre machines ; une migration V0 exige --prune.
    # EN : Portable identifiers across machines; a V0 migration requires --prune.
    for chunk in chunks:
        source = Path(chunk.metadata["source"])
        chunk.metadata["source"] = "data/" + source.relative_to(DATA_DIR).as_posix()
    new_ids = {generate_point_id(chunk) for chunk in chunks}
    if len(new_ids) != len(chunks):
        raise ValueError("Duplicate chunk identifiers; ingestion aborted.")
    ensure_collection(corpus_name)
    old_ids = existing_ids(corpus_name) - new_ids
    if old_ids and not prune:
        raise ValueError(f"{len(old_ids)} obsolete points; rerun with --prune to synchronize.")
    vectors = embed_documents(chunks)
    index_points(corpus_name, chunks, vectors)
    ensure_text_index(corpus_name)
    if old_ids:
        prune_points(corpus_name, old_ids)
    print(f"{corpus_name}: {len(chunks)} chunks, {len(old_ids)} obsolete points removed.")


def ingest_all_corpora(*, prune: bool = False, index_only: bool = False) -> None:
    for path in sorted(DATA_DIR.iterdir()):
        if path.is_dir():
            if index_only:
                ensure_text_index(path.name)
            else:
                ingest_corpus(path.name, prune=prune)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", help="One corpus directory; default: all")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--index-only", action="store_true", help="Add BM25 to existing collections")
    group.add_argument("--prune", action="store_true", help="Remove stale points after successful reindexing")
    args = parser.parse_args()
    if args.corpus:
        corpus_directory(args.corpus)
        if args.index_only:
            ensure_text_index(args.corpus)
        else:
            ingest_corpus(args.corpus, prune=args.prune)
    else:
        ingest_all_corpora(prune=args.prune, index_only=args.index_only)


if __name__ == "__main__":
    main()
