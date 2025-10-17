# Migration Guide: API v1 → v2

## Overview

PlaMol API v2 is a complete rewrite with simplified architecture and better performance.

## What Changed

### Endpoints

| v1 | v2 | Status |
|----|----|----|
| `POST /api/analyze` | `POST /api/v1/analyze` | ✅ Works (API versioned) |
| `GET /api/stream/:id` | `GET /api/v1/stream/:id` | ✅ Works (compatible) |
| `GET /api/results/:id` | `GET /api/v1/session/:id` | ⚠️ Renamed |
| `GET /api/session/:id` | `GET /api/v1/session/:id` | ✅ Works (consolidated) |
| `GET /api/sessions` | `GET /api/v1/sessions` | ✅ Works |

### Response Format Changes

#### Session Response

**v1:**
```json
{
  "id": "...",
  "thinkingSteps": [...],
  "scientistAnswers": [...],
  "knowledgeSources": [...],
  "molecularProperties": {...},
  "finalAnswer": "..."
}
```

**v2:**
```json
{
  "id": "...",
  "result": {
    "thinking_steps": [...],
    "scientist_answers": [...],
    "knowledge": [...],
    "properties": {...},
    "final_answer": "..."
  }
}
```

**Change**: All result data moved into `result` object, using `snake_case`.

### Event Changes

SSE events remain largely compatible, but some differences:

| Event | v1 | v2 |
|-------|----|----|
| Thinking steps | `thinking_step` | `agent_thinking` |
| Properties | `molecular_properties` | `properties` |
| Knowledge | `knowledge_source` | `knowledge` |
| Scientist | `scientist_answer` | (included in result) |
| Final answer | `final_answer` | `answer` |

### Database Changes

**v1:** Multiple tables, complex relationships
- `api_sessions`
- `api_generations`

**v2:** Single table, JSON blob
- `sessions` (stores everything)

**Migration needed:** Data in `plamol.db` is NOT compatible. v2 uses `plamol_v2.db`.

### Configuration Changes

**v1:**
```python
# Hardcoded CORS in main.py
allow_origins=[
    "http://localhost:5173",
    ...
]
```

**v2:**
```bash
# Environment variable
export CORS_ORIGINS="http://localhost:5173,http://localhost:3000"
```

### Architecture Changes

| Aspect | v1 | v2 |
|--------|----|----|
| Event delivery | In-memory queues only | Redis pub/sub + fallback |
| Workflow execution | Blocking `invoke()` | Async `asyncio.to_thread()` |
| Database | Sync with async wrappers | True async SQLAlchemy |
| Timeout | None | 5 minutes |
| Queue cleanup | Manual (buggy) | Automatic |
| Horizontal scaling | ❌ Not possible | ✅ Redis-ready |

## Frontend Migration

### Update API calls

```typescript
// v1
const response = await fetch('/api/analyze', { ... })

// v2
const response = await fetch('/api/v1/analyze', { ... })
```

### Update SSE event handlers

```typescript
// v1
eventSource.addEventListener('thinking_step', ...)
eventSource.addEventListener('molecular_properties', ...)
eventSource.addEventListener('knowledge_source', ...)
eventSource.addEventListener('final_answer', ...)

// v2
eventSource.addEventListener('agent_thinking', ...)
eventSource.addEventListener('properties', ...)
eventSource.addEventListener('knowledge', ...)
eventSource.addEventListener('answer', ...)
```

### Update result parsing

```typescript
// v1
const { thinkingSteps, molecularProperties, finalAnswer } = session

// v2
const { result } = session
const { thinking_steps, properties, final_answer } = result
```

## Deployment Changes

### Dependencies

**v1:**
```txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
sse-starlette==2.0.0
sqlalchemy==2.0.23
aiosqlite==0.20.0
```

**v2:**
```txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
sse-starlette==2.0.0
sqlalchemy==2.0.25
aiosqlite==0.19.0
redis==5.0.1  # NEW (optional)
```

### Environment Variables

**New in v2:**
- `CORS_ORIGINS` - Configure CORS dynamically

**Still required:**
- `GROQ_API_KEY`
- `TAVILY_API_KEY`

### Optional: Redis Setup

```bash
# macOS
brew install redis
brew services start redis

# Ubuntu
sudo apt install redis-server
sudo systemctl start redis

# Docker
docker run -d -p 6379:6379 redis:alpine
```

## Step-by-Step Migration

### 1. Backup existing data (if needed)

```bash
cp plamol.db plamol_v1_backup.db
```

### 2. Install v2 dependencies

```bash
cd api
pip install -r requirements.txt
```

### 3. (Optional) Setup Redis

See README.md for installation instructions.

### 4. Update environment variables

```bash
# Add to your .env or export
export CORS_ORIGINS="http://localhost:5173,http://localhost:3000"
```

### 5. Test v2 API

```bash
# Start server
python main.py

# Run test
python test_api.py
```

### 6. Update frontend

- Change endpoint URLs to `/api/v1/*`
- Update event handler names
- Update response parsing

### 7. Deploy

Stop v1, deploy v2. No gradual rollout needed (breaking changes).

## Backward Compatibility

**None.** v2 is a breaking change. Frontend must be updated simultaneously.

**Why no compatibility?**
- Simplified architecture required breaking changes
- Better to have clean v2 than complex v1 compatibility layer
- Small user base (PoC phase)

## Rollback Plan

If v2 has issues:

1. Stop v2 API
2. Restore v1 code from git
3. Restart v1 API
4. Data in `plamol_v2.db` is separate, won't interfere

## Testing Checklist

- [ ] API starts without errors
- [ ] `/health` returns healthy
- [ ] Can create new session
- [ ] SSE stream works
- [ ] Events are received in order
- [ ] Final results available after completion
- [ ] Sessions list works
- [ ] Timeout works (test with long query)
- [ ] Error handling works (test with invalid input)
- [ ] Multiple concurrent sessions work

## Support

If you encounter issues:
1. Check logs in terminal
2. Check `/health` endpoint
3. Verify Redis is running (if using)
4. Check environment variables are set
5. Review README.md troubleshooting section

## Performance Expectations

v2 should be:
- **Faster request latency** (proper async)
- **More reliable** (timeout protection)
- **Less memory usage** (automatic cleanup)
- **Better under load** (Redis pub/sub)

If you don't see improvements, check configuration.

