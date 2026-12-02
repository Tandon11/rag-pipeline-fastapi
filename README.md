# Local RAG Pipeline (FastAPI + Redis RQ + Qdrant + Gemini)

An asynchronous Retrieval-Augmented Generation (RAG) service built with **FastAPI**, **Redis + RQ** for background job execution, **Qdrant** for local vector storage, **SentenceTransformers** for local embeddings, and **Google Gemini** for answer generation.

## Architecture Flow

1. Client sends a question to `POST /chat`.
2. FastAPI enqueues `process_query` into **Redis** via **RQ** and immediately returns a `job_id`.
3. The **RQ Worker** picks up the job, embeds the query locally, retrieves relevant PDF chunks from **Qdrant**, and generates an answer with **Gemini**.
4. Client polls `GET /job-status?query_job_id=<job_id>` to check job status (`queued`, `started`, `finished`, `failed`) and fetch the result.

## Project Structure

```text
udemy-genai-python-main/
├── .env                         # Secrets (gitignored)
├── venv/                        # Python virtual environment
└── rag/
    ├── __init__.py
    ├── docker-compose.yml       # Qdrant & Redis services
    ├── index.py                 # PDF chunking & Qdrant ingestion script
    ├── main.py                  # Uvicorn entry point
    ├── server.py                # FastAPI routes (/ , /chat, /job-status)
    ├── run_worker.sh            # One-command RQ worker launcher
    ├── nodejs.pdf               # Sample source document
    ├── queues/
    │   ├── __init__.py
    │   └── rq_client.py         # Authenticated Redis + RQ Queue client
    └── workers/
        ├── __init__.py
        └── worker.py            # Background job (process_query)
```

---

## Architecture HLD

```mermaid
flowchart TB
    subgraph Indexing["📦 1. Offline Indexing Phase"]
        direction LR
        PDF["📄 Source PDF<br/>rag/nodejs.pdf"]
        Indexer["⚙️ PDF Loader & Chunker<br/>rag/index.py"]
        EmbedModel["🧠 Local Embeddings<br/>SentenceTransformers"]

        PDF --> Indexer
        Indexer --> EmbedModel
    end

    subgraph Docker["🐳 Docker Infrastructure (127.0.0.1)"]
        direction LR
        Qdrant[("🟣 Qdrant Vector DB<br/>:6333")]
        Redis[("🔴 Redis Broker & Result Store<br/>:6379 • Auth via .env")]
    end

    subgraph Retrieval["⚡ 2. Online Retrieval & Generation Phase (Async RQ)"]
        direction TB
        Client["🌐 Client / Swagger UI<br/>:8000/docs"]
        API["🚀 FastAPI Server<br/>rag/server.py (:8000)"]
        Worker["🛠️ RQ SimpleWorker<br/>rag/workers/worker.py"]
        Gemini["✨ Google Gemini API<br/>gemini-3.5-flash-lite"]

        Client -->|"1. POST /chat (user_query)"| API
        API -.->|"3. Return job_id (queued)"| Client
        Worker -->|"7. System prompt + chunks + query"| Gemini
        Gemini -->|"8. Generated response.text"| Worker
        Client -->|"10. GET /job-status?query_job_id=..."| API
    end

    EmbedModel -->|"Upsert chunk vectors + page metadata"| Qdrant
    API -->|"2. Enqueue process_query"| Redis
    Redis -->|"4. Dequeue job"| Worker
    Worker -->|"5. Embed query & similarity search"| Qdrant
    Qdrant -->|"6. Top-k relevant chunks"| Worker
    Worker -->|"9. Store status & result"| Redis
    API -.->|"11. Fetch status / result / error"| Redis

    %% Phase Container Styling
    style Indexing fill:#eff6ff,stroke:#3b82f6,stroke-width:2px,color:#1e3a8a
    style Docker fill:#ecfeff,stroke:#06b6d4,stroke-width:2px,color:#164e63
    style Retrieval fill:#f0fdf4,stroke:#10b981,stroke-width:2px,color:#065f46

    %% Component Styling (High-contrast across Light & Dark themes)
    classDef source fill:#334155,stroke:#0f172a,stroke-width:2px,color:#ffffff
    classDef process fill:#2563eb,stroke:#1d4ed8,stroke-width:2px,color:#ffffff
    classDef ml fill:#6366f1,stroke:#4338ca,stroke-width:2px,color:#ffffff
    classDef qdrant fill:#7c3aed,stroke:#5b21b6,stroke-width:2px,color:#ffffff
    classDef redis fill:#dc2626,stroke:#991b1b,stroke-width:2px,color:#ffffff
    classDef client fill:#d97706,stroke:#92400e,stroke-width:2px,color:#ffffff
    classDef api fill:#0d9488,stroke:#115e59,stroke-width:2px,color:#ffffff
    classDef worker fill:#059669,stroke:#065f46,stroke-width:2px,color:#ffffff
    classDef llm fill:#4f46e5,stroke:#3730a3,stroke-width:2px,color:#ffffff

    class PDF source
    class Indexer process
    class EmbedModel ml
    class Qdrant qdrant
    class Redis redis
    class Client client
    class API api
    class Worker worker
    class Gemini llm
```

## Prerequisites

- Python 3.10+ with virtual environment (`venv`)
- Docker Desktop running locally
- Google Gemini API key

---

## 1. Configure Environment Variables

Create a `.env` file in the **project root** (`udemy-genai-python-main/.env`) and ensure `.env` is listed in `.gitignore`:

```env
GOOGLE_API_KEY=your_gemini_api_key
REDIS_PASSWORD=your_local_redis_password
```

*(Avoid special URL characters like `@`, `:`, `#`, or `/` in `REDIS_PASSWORD` so Redis connection URLs parse cleanly.)*

---

## 2. Start Docker Services (Qdrant & Redis)

Because `.env` lives in the parent folder while `docker-compose.yml` is inside `rag/`, pass `--env-file` explicitly so Redis loads `REDIS_PASSWORD` instead of defaulting to a blank password.

**From the project root (`udemy-genai-python-main/`):**
```bash
docker compose -f rag/docker-compose.yml --env-file .env up -d
```

**Or from inside `rag/`:**
```bash
cd rag
docker compose --env-file ../.env up -d
cd ..
```

### Verify Containers
- **Qdrant Dashboard:** Open `http://localhost:6333/dashboard`
- **Redis Authentication:**
  ```bash
  # Should return: NOAUTH Authentication required.
  docker exec rag-redis-1 redis-cli ping

  # Should return: PONG
  set -a && source .env && set +a
  docker exec rag-redis-1 redis-cli -a "$REDIS_PASSWORD" ping
  ```

---

## 3. Index the Document (One-Time / When PDF Changes)

From the **project root** (`udemy-genai-python-main/`) with `venv` active:

```bash
source venv/bin/activate
python -m rag.index
```

Confirm your collection and vectors exist in the Qdrant Web UI (`http://localhost:6333/dashboard`).

---

## 4. Run the Application (Two Terminals)

Always run both the server and the worker from the **project root (`udemy-genai-python-main/`)** so Python resolves `rag.*` package imports identically across FastAPI and RQ.

### Terminal 1 — FastAPI Server

```bash
source venv/bin/activate
python -m rag.main
```

- Server URL: `http://localhost:8000`
- Interactive Swagger UI: `http://localhost:8000/docs`

### Terminal 2 — RQ Background Worker

Make the launcher script executable once:

```bash
chmod +x rag/run_worker.sh
```

Start the worker from the project root:

```bash
./rag/run_worker.sh
```

#### Reference: `rag/run_worker.sh`
```bash
#!/usr/bin/env bash
set -euo pipefail

# Activate venv automatically if not already active
if [ -z "${VIRTUAL_ENV:-}" ]; then
  source venv/bin/activate
fi

# Load REDIS_PASSWORD and API keys from root .env
set -a && source .env && set +a

# Add current directory so RQ resolves package imports (e.g., rag.workers.worker)
export PYTHONPATH=.

# Avoid HuggingFace tokenizer thread warnings
export TOKENIZERS_PARALLELISM=false

# Use SimpleWorker on macOS to prevent fork() SIGABRT (signal 6) crashes with PyTorch/SentenceTransformers
exec rq worker -w rq.SimpleWorker --with-scheduler --url "redis://:${REDIS_PASSWORD}@localhost:6379"
```

*(Why `SimpleWorker`? On macOS, RQ's default forking worker triggers `signal 6` (`SIGABRT`) when executing jobs that load PyTorch/`SentenceTransformers`. `SimpleWorker` runs in-process without `fork()` and keeps the embedding model warm across requests.)*

---

## 5. Test the API

Open **`http://localhost:8000/docs`** in your browser or use `curl`:

1. **Health Check**
   ```bash
   curl http://localhost:8000/
   ```

2. **Enqueue a Query**
   ```bash
   curl -X POST "http://localhost:8000/chat?user_query=What%20is%20Node.js%3F"
   ```
   Returns:
   ```json
   {
     "status": "queued",
     "job_id": "<your-job-id>"
   }
   ```

3. **Fetch Result**
   ```bash
   curl "http://localhost:8000/job-status?query_job_id=<your-job-id>"
   ```

---

## Useful Commands

| Task | Command (from `udemy-genai-python-main/`) |
| :--- | :--- |
| Check running containers | `docker compose -f rag/docker-compose.yml ps` |
| View container logs | `docker compose -f rag/docker-compose.yml logs -f` |
| Inspect Redis CLI | `docker exec -it rag-redis-1 redis-cli -a "$REDIS_PASSWORD"` |
| Stop & remove containers | `docker compose -f rag/docker-compose.yml --env-file .env down` |