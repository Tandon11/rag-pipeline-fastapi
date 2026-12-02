# PDF RAG Q&A Assistant

A lightweight Retrieval-Augmented Generation (RAG) pipeline in Python for querying PDF documents with page-level citations. It combines offline local embeddings, a Docker-hosted Qdrant vector database, and the Google Gemini API.

## How It Works

1. **Ingestion & Chunking:** Extracts text from PDFs (`PyPDFLoader`) and splits it into overlapping chunks (`RecursiveCharacterTextSplitter`).
2. **Local Vector Embeddings:** Generates 384-dimensional normalized embeddings offline using `sentence-transformers/all-MiniLM-L6-v2`—avoiding external embedding API rate limits and costs.
3. **Vector Search:** Stores and retrieves relevant document chunks via semantic similarity in a local Qdrant instance (`langchain-qdrant`).
4. **Grounded Generation:** Passes retrieved context and metadata to Google Gemini (`google-genai` SDK) to generate answers strictly grounded in the PDF, citing exact page numbers.

## Tech Stack

- **Language & Orchestration:** Python, LangChain (`langchain-core`, `langchain-community`, `langchain-text-splitters`)
- **Embeddings:** SentenceTransformers (`all-MiniLM-L6-v2`)
- **Vector Database:** Qdrant (Docker)
- **LLM:** Google Gemini (`google-genai`)

## Quick Start

1. **Start Qdrant in Docker:**
   ```bash
   docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant
   ```
2. **Configure environment variables (`.env`):**
   ```env
   GOOGLE_API_KEY=your_gemini_api_key
   EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
   ```
3. **Index a PDF and start querying:**
   ```bash
   python index.py   # Loads PDF and stores embeddings in Qdrant
   python chat.py    # Prompts for a question and returns cited answers
   ```
