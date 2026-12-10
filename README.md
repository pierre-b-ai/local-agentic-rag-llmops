# Local Agentic RAG & LLMOps

A local-first document intelligence platform exploring advanced RAG architectures, agentic workflows and LLMOps, with a focus on **data sovereignty, modularity, reproducibility and software engineering**.

**Current version: V3 — Agentic RAG**

## Key Features

- Fully local document processing and LLM inference.
- Dense, BM25 and hybrid RRF retrieval with Qdrant.
- Modular ingestion and generation pipelines.
- PDF, TXT and Markdown support.
- Dynamic corpus and LLM selection.
- Context-based answers with source citations.
- Retrieved passages and mode-specific ranking scores.
- End-to-end request latency measurement.
- Selectable baseline and bounded LangGraph agentic workflows, with evidence grading and conditional query rewriting.
- Configurable thinking mode for supported local models and paired workflow evaluation.
- 1,000 synthetic documents across 10 domains.
- 315 evaluation questions.
- Offline operation after initial provisioning.
- One-click application startup on Windows.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, Uvicorn |
| Frontend | Next.js, React, TypeScript |
| RAG framework | LangChain |
| Vector database | Qdrant 1.20.2 |
| LLM inference | Ollama — selectable local models (MiMo 9B Q8 reference benchmark) |
| Embeddings | BAAI/bge-small-en-v1.5 |
| Infrastructure | Docker Compose |
| Agent orchestration | LangGraph |
| Observability | Langfuse (planned) |
| Automated testing | Pytest |

## Architecture

```text
                    Next.js UI
                        |
                     FastAPI
                        |
                   RAG Pipeline
                  /            \
             Retrieval       Generation
                 |                |
              Qdrant           Ollama

Documents → Loading → Chunking → Embeddings → Qdrant
```

The backend separates document ingestion, embeddings, vector storage, retrieval, prompt construction and generation into dedicated modules. The frontend uses reusable components and a typed API client.

## Document Corpora

The project includes ten synthetic corpora covering industrial engineering, cybersecurity, regulatory compliance, finance and insurance, software and IT, logistics, human resources, customer support, engineering and procurement.

The enhanced industrial corpus includes conflicting specifications, superseded revisions and approved technical requirements.

All documents are fictional. The 315 evaluation questions provide reference answers and expected documentary evidence for reproducible benchmarks.

## Installation

**Prerequisites:** Python 3.12, Node.js 20.9+, Docker Compose, Ollama and Git.

Reference development environment: Windows 11, Ryzen 7 7800X3D, RTX 5070 Ti 16 GB and 64 GB RAM. These are not minimum hardware requirements.

```powershell
git clone https://github.com/pierre-b-ai/local-agentic-rag-llmops.git
cd local-agentic-rag-llmops

py -3.12 -m venv venv-agentic-rag
.\venv-agentic-rag\Scripts\Activate.ps1
python -m pip install -r requirements.txt -c constraints-local.txt

cd frontend
npm ci
cd ..
```

Ensure Docker Desktop and Ollama are running. Download the required models and start Qdrant:

```powershell
ollama pull gemma4:12b
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-small-en-v1.5', device='cpu')"
docker compose pull
docker compose up -d
```

Initialize the document collections once:

```powershell
cd backend
python -m app.ingestion
cd ..
```

For existing V0 collections, run `python -m app.ingestion --index-only` from `backend` instead: no re-embedding needed. See [V1 migration](docs/V1.md).

Dependencies and the Qdrant image version are pinned to improve reproducibility. The constraints file reflects the reference Windows environment.

## Running the Application

### Quick Start (Windows)

Once the initial setup is complete, double-click `start.bat` in the project root.

The launcher automatically:

- Checks Docker and Ollama availability.
- Starts Qdrant.
- Launches the FastAPI backend.
- Launches the Next.js frontend.
- Opens the application in the default browser.

To stop the backend and frontend, press `Ctrl+C` in their respective terminals. Qdrant and Ollama remain available.

### Manual Startup

Start Qdrant and ensure Ollama is running.

```powershell
docker compose up -d --pull never
```

**Backend — from the project root:**

```powershell
.\venv-agentic-rag\Scripts\Activate.ps1
$env:HF_HUB_OFFLINE='1'
$env:HF_HUB_DISABLE_TELEMETRY='1'
$env:LANGCHAIN_TRACING_V2='false'
$env:LANGSMITH_TRACING='false'

python -m uvicorn app.main:app --app-dir backend
```

**Frontend — in a separate terminal, from the project root:**

```powershell
cd frontend
$env:NEXT_TELEMETRY_DISABLED='1'
npm run dev -- --hostname 127.0.0.1 --port 3001
```

| Service | Address |
|---|---|
| Application | http://localhost:3001 |
| API documentation | http://localhost:8000/docs |
| Qdrant dashboard | http://localhost:6333/dashboard |

## Validation

V0 has successfully undergone:

- Python syntax, import and dependency checks.
- TypeScript, ESLint and Next.js build validation.
- End-to-end RAG functional testing.
- Dynamic corpus and LLM switching.
- Offline operation testing.

### Example: Document Revision Conflict

**Question:** What is the approved maximum bearing vibration for P-101?

| Retrieval rank | Document status | Value |
|---|---|---|
| 1 | Superseded revision B | 5.6 mm/s |
| 2 | Approved revision C | 4.5 mm/s |

Despite the obsolete document ranking first, the LLM correctly identified the applicable specification:

> The approved maximum bearing vibration for P-101 is 4.5 mm/s [2].

This selected test demonstrates successful interpretation of conflicting documentary evidence. It is not a quantitative performance benchmark.

See [evaluation protocol](docs/V2.md) for runnable retrieval and generation benchmarks.

### V3 — Held-out industrial benchmark

On 10 December 2026, both workflows answered the same 54 held-out synthetic industrial questions (48 answerable, 6 unanswerable; 108 executions). Both used the same local model (`mimo-v2.6:9b-q8_0`), hybrid retrieval and thinking disabled. The model was selected using the development split before testing.

| Metric | Baseline | Agentic |
|---|---:|---:|
| Reference match (lexical proxy) | 58.33% | **83.33%** |
| Final-context document recall | 86.46% | **100.00%** |
| Final-context document precision | 26.55% | **93.23%** |
| Correct abstention (unanswerable) | 6/6 | 6/6 |
| Mean workflow latency (warm) | 2.89 s | 3.93 s |
| Technical errors | 0/54 | 0/54 |

The agentic workflow improved reference match by **25 percentage points** at an average additional workflow latency of 1.04 s. These results concern this synthetic benchmark, not a guarantee of production accuracy. Document-level recall does not guarantee that the required passage is present. The reported latency excludes model warmup and HTTP/API validation.

See [V3 architecture, evaluation and limitations](docs/V3.md) for the full protocol, development comparisons, category breakdown and failure analysis.

## Data Sovereignty and Current Limitations

Document processing, embeddings, vector storage and LLM inference run locally. Internet access is required for initial provisioning, but not for normal RAG execution.

Current limitations include non-transactional ingestion, intermittent cold-start and model-switching errors, and the absence of production-level security hardening.

Full clean-environment reproducibility, network traffic auditing and broader real-world validation remain to be completed. V3 quantitative evaluation is limited to the documented synthetic industrial split.

## Roadmap

| Version | Scope | Status |
|---|---|---|
| V0 | Dense RAG and modular full-stack baseline | Implemented |
| V1 | Hybrid retrieval, BM25, RRF and document lifecycle | Implemented |
| V2 | Retrieval and generation evaluation | Implemented |
| V3 | Agentic orchestration with LangGraph | Implemented and evaluated |
| V4 | LLMOps, Langfuse and model comparison | Planned |
| V5 | Robustness, security, testing and industrialization | Planned |
| V6 | Business profiles, benchmarks and final consolidation | Planned |

## License

License selection pending.
