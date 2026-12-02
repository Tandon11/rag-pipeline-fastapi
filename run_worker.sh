#!/usr/bin/env bash
set -euo pipefail

if [ -z "${VIRTUAL_ENV:-}" ]; then
  source venv/bin/activate
fi

set -a && source .env && set +a

# Add current directory so RQ can resolve package imports (e.g., rag.workers.worker)
export PYTHONPATH=.

# Avoid HuggingFace tokenizer thread-fork warnings
export TOKENIZERS_PARALLELISM=false

# Use SimpleWorker on macOS to avoid fork() SIGABRT crashes with PyTorch/SentenceTransformers
exec rq worker -w rq.SimpleWorker --with-scheduler --url "redis://:${REDIS_PASSWORD}@localhost:6379"