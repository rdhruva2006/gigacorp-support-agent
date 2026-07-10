# GigaCorp Customer Support RAG Agent

A production-quality, end-to-end Customer Support AI Agent with **Retrieval-Augmented Generation (RAG)** and **conversational memory** for a fictional company called GigaCorp.

## Architecture

```mermaid
graph TB
    subgraph Frontend["Frontend (React + Vite + Tailwind)"]
        UI[Chat UI] --> API[API Client]
    end

    subgraph Backend["Backend (FastAPI + LangGraph)"]
        Server[FastAPI Server] --> Graph[LangGraph Agent]
        
        subgraph AgentGraph["LangGraph State Graph"]
            Retrieve[1. Retrieve Node] --> Generate[2. Generate Node]
            Generate --> Cite[3. Cite Sources Node]
            Cite --> Update[4. Update Memory Node]
        end

        Graph --> AgentGraph
        Retrieve --> FAISS[(FAISS Vector Store)]
        Retrieve --> Embeddings[HuggingFace Embeddings<br/>all-MiniLM-L6-v2]
        Generate --> Claude[Claude API<br/>claude-sonnet-4-20250514]
        Update --> SQLite[(SQLite Checkpointer)]
    end

    API -->|HTTP POST /chat| Server
    API -->|HTTP POST /new-session| Server
    API -->|HTTP GET /health| Server

    subgraph KnowledgeBase["Knowledge Base"]
        FAQ[gigacorp_faq.txt] --> Ingest[ingest.py]
        Ingest --> FAISS
    end
```

## Features

- **RAG-powered answers**: Retrieves relevant context from GigaCorp's knowledge base before generating responses
- **Structured citations**: Every factual claim includes source section and line numbers, rendered as expandable chips in the UI
- **Conversational memory**: Resolves follow-up questions (pronouns, implied subjects) using conversation history persisted via SQLite
- **Professional UI**: SaaS-grade chat interface with sidebar, typing indicators, suggestion chips, and mobile responsiveness
- **Error resilience**: Graceful handling of missing context, API errors, and network failures

## How Memory Works

The agent uses **LangGraph's SqliteSaver checkpointer** to persist conversation state:

1. Each conversation is identified by a unique `thread_id` (UUID)
2. The frontend stores `thread_id` in `sessionStorage` so page refreshes maintain context
3. The backend persists the full message history in SQLite, so conversations survive backend restarts
4. On each turn, the **retrieve** node rewrites the user's question into a standalone query using conversation history (e.g., "How much does it cost?" → "How much does international shipping to India cost?")

## How Citations Work

1. The **retrieve** node fetches the top-4 most relevant chunks from FAISS, each tagged with source file, section name, and line range
2. The **generate** node instructs Claude to cite sources using `[Source: section, lines X-Y]` format
3. The **cite_sources** node extracts these citations and structures them as `{text, section, lines}` objects
4. The API returns citations as structured data alongside the answer
5. The frontend renders them as expandable `📎 Sources (n)` chips below agent messages

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Vite, Tailwind CSS, lucide-react, react-markdown |
| Backend | Python 3.11, FastAPI, LangGraph |
| LLM | Anthropic Claude (claude-sonnet-4-20250514) via langchain-anthropic |
| Vector Store | FAISS (local, free) |
| Embeddings | sentence-transformers/all-MiniLM-L6-v2 (local, free) |
| Memory | LangGraph SqliteSaver (SQLite) |

## Local Development Setup

### Prerequisites

- Python 3.11+
- Node.js 18+
- An [Anthropic API key](https://console.anthropic.com/)

### Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# Build the FAISS vector store index
python ingest.py

# Start the backend server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`. Verify with:
```bash
curl http://localhost:8000/health
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Configure environment (optional for local dev - defaults to localhost:8000)
cp .env.example .env

# Start the dev server
npm run dev
```

The frontend will be available at `http://localhost:5173`.

### Running Tests

```bash
cd backend

# Activate your virtual environment first, then:
pytest tests/test_memory.py -v
```

> **Note**: Tests require a running backend with a valid `ANTHROPIC_API_KEY` and a built FAISS index.

## Deployment

### Backend → Render

1. Create a new **Web Service** on [Render](https://render.com)
2. Connect your GitHub repository
3. Configure:
   - **Root Directory**: `backend`
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt && python ingest.py`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Add environment variable: `ANTHROPIC_API_KEY` = your key
5. Deploy

### Backend → Hugging Face Spaces (Alternative)

1. Create a new Space with **Docker** SDK
2. Add a `Dockerfile` in `backend/`:
   ```dockerfile
   FROM python:3.11-slim
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt
   COPY . .
   RUN python ingest.py
   EXPOSE 7860
   CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "7860"]
   ```
3. Add `ANTHROPIC_API_KEY` as a Space secret
4. Push to the Space repository

### Frontend → Vercel

1. Create a new project on [Vercel](https://vercel.com)
2. Connect your GitHub repository
3. Configure:
   - **Root Directory**: `frontend`
   - **Framework Preset**: Vite
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
4. Add environment variable: `VITE_API_URL` = your deployed backend URL (e.g., `https://gigacorp-backend.onrender.com`)
5. Deploy

### CORS Configuration

After deploying, update the CORS configuration in `backend/main.py` to include your Vercel frontend URL:

```python
origins = [
    "http://localhost:5173",
    "https://your-app.vercel.app",  # Add your Vercel URL
]
```

## Project Structure

```
gigacorp-support-agent/
├── backend/
│   ├── main.py                  # FastAPI app, CORS, routes
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── graph.py             # LangGraph state graph (core agent logic)
│   │   ├── retriever.py         # FAISS setup + retrieval
│   │   ├── memory.py            # SqliteSaver checkpointer config
│   │   └── prompts.py           # System + generation prompts
│   ├── data/
│   │   └── gigacorp_faq.txt     # Knowledge base (line-numbered FAQ)
│   ├── ingest.py                # Builds/persists FAISS index
│   ├── requirements.txt
│   ├── .env.example
│   └── tests/
│       └── test_memory.py       # Multi-turn memory test
├── frontend/
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── index.css
│   │   ├── components/
│   │   │   ├── ChatWindow.jsx
│   │   │   ├── MessageBubble.jsx
│   │   │   ├── SourceChip.jsx
│   │   │   ├── Sidebar.jsx
│   │   │   ├── TypingIndicator.jsx
│   │   │   ├── EmptyState.jsx
│   │   │   └── ChatInput.jsx
│   │   └── lib/
│   │       └── api.js
│   ├── index.html
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── vite.config.js
│   ├── package.json
│   └── .env.example
├── .gitignore
└── README.md
```

## License

MIT
