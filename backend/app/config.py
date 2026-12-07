"""FR : Configuration locale partagée ; modèles déjà téléchargés requis.
EN : Shared local configuration; previously downloaded models are required.
"""
import os
from pathlib import Path

# FR : FONCTIONNEMENT LOCAL
# EN : LOCAL OPERATION

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

# FR : CHEMINS DU PROJET
# EN : PROJECT PATHS

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"

# FR : QDRANT
# EN : QDRANT

QDRANT_URL = "http://localhost:6333"

# FR : EMBEDDINGS
# EN : EMBEDDINGS

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
EMBEDDING_DEVICE = "cpu"
EMBEDDING_DIMENSION = 384

# FR : CHUNKING
# EN : CHUNKING

CHUNK_SIZE = 500
CHUNK_OVERLAP = 75

# FR : RETRIEVAL
# EN : RETRIEVAL

TOP_K = 8

# FR : LLM - OLLAMA
# EN : LLM - OLLAMA

OLLAMA_URL = "http://localhost:11434"
LLM_MODEL = "gemma4:12b"
LLM_TEMPERATURE = 0.1
LLM_CONTEXT_SIZE = 8192

# FR : Candidats par branche avant fusion RRF.
# EN : Candidates per retrieval branch before RRF fusion.
PREFETCH_K = 32
RRF_K = 60
