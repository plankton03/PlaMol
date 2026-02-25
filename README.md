# PlaMol

PlaMol is a multi-agent molecular analysis system. It combines a FastAPI backend with a React frontend to run structured workflows: normalizing input, analyzing structure, querying property models, gathering knowledge, and producing consensus answers via multiple scientist agents and a chief scientist.

## Prerequisites

- **Python 3.8+**
- **Node.js 18+** (for the frontend)
- **API keys**: Groq and Tavily (required for the backend)

## Environment Variables

Set these before running the API:

| Variable | Description | Required |
|----------|-------------|----------|
| `GROQ_API_KEY` | Groq API key for LLM calls | Yes |
| `TAVILY_API_KEY` | Tavily API key for search | Yes |
| `CORS_ORIGINS` | Comma-separated allowed origins (e.g. `http://localhost:3000`) | No (defaults include common dev origins) |
| Redis | Optional; used for pub/sub when scaling. If unavailable, the API uses in-memory queues. | No |

Example:

```bash
export GROQ_API_KEY="your_groq_key"
export TAVILY_API_KEY="your_tavily_key"
```

## Installation

### 1. Core / PlaMol dependencies

From the project root:

```bash
pip install -r requirements.txt
```

This installs LangChain, LangGraph, RDKit, and other dependencies used by the PlaMol workflow.

### 2. API dependencies

```bash
cd api
pip install -r requirements.txt
cd ..
```

### 3. Frontend

```bash
cd frontend
npm install
# or run the setup script:
# ./setup.sh
cd ..
```

## Running the project

### Start the API

From the project root:

```bash
cd api
python main.py
```

Or with uvicorn directly:

```bash
cd api
uvicorn main:app --host 0.0.0.0 --port 8000
```

- API base URL: **http://localhost:8000**
- Interactive docs: **http://localhost:8000/docs**

### Start the frontend

In a separate terminal:

```bash
cd frontend
npm run dev
```

The frontend is served at **http://localhost:3000** (see [frontend/vite.config.ts](frontend/vite.config.ts)). It talks to the API via `VITE_API_BASE_URL`, which defaults to `http://localhost:8000/api/v1`; no extra config is needed for local development.

## Quick test

1. **Health check**
   ```bash
   curl http://localhost:8000/health
   ```

2. **Start an analysis**
   ```bash
   curl -X POST http://localhost:8000/api/v1/analyze \
     -H "Content-Type: application/json" \
     -d '{"prompt": "Analyze aspirin", "agent_mode": "multi-agent"}'
   ```
   Copy the `session_id` from the response.

3. **Stream events (SSE)**
   ```bash
   curl -N http://localhost:8000/api/v1/stream/{session_id}
   ```

4. **Get final results**
   ```bash
   curl http://localhost:8000/api/v1/session/{session_id}
   ```

For more examples and endpoint details, see [api/QUICKSTART.md](api/QUICKSTART.md) and [api/README.md](api/README.md).

## Optional: Redis

Redis is optional. Without it, the API uses in-memory queues and works for a single instance. Use Redis if you need multiple API instances or horizontal scaling. See [api/README.md](api/README.md) for setup.

## Documentation

| Document | Description |
|----------|-------------|
| [api/README.md](api/README.md) | API endpoints, events, configuration |
| [api/QUICKSTART.md](api/QUICKSTART.md) | Short API quick start |
| [frontend/README.md](frontend/README.md) | Frontend setup and scripts |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | High-level system architecture and diagrams |

Agent-specific READMEs are under [PlaMol/Agents/](PlaMol/Agents/) (e.g. Chief_Scientist, Normalizer, PropertyExpert, Questioner, Scientist, Structural_Analyzer).
