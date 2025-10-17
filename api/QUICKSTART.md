# PlaMol API v2 - Quick Start Guide

Get up and running in 5 minutes.

## Prerequisites

- Python 3.8+
- PlaMol dependencies installed
- Environment variables set (GROQ_API_KEY, TAVILY_API_KEY)

## 1. Install Dependencies

```bash
cd api
pip install -r requirements.txt
```

## 2. Start Server

```bash
python main.py
```

You should see:
```
================================================================================
🚀 Starting PlaMol API v2
================================================================================
✅ Database initialized at: .../plamol_v2.db
⚠️  Redis unavailable - using in-memory fallback
================================================================================
✅ API Server Ready
================================================================================
```

Server is now running at: **http://localhost:8000**

## 3. Test with cURL

Open a new terminal:

```bash
# Health check
curl http://localhost:8000/health

# Start analysis
curl -X POST http://localhost:8000/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Analyze aspirin", "agent_mode": "single-agent"}'

# Copy the session_id from response, then stream events:
curl -N http://localhost:8000/api/v1/stream/{session_id}
```

## 4. Test with Python

```bash
python test_api.py
```

This runs a complete end-to-end test.

## 5. Test with Browser

Open: http://localhost:8000/docs

This is the interactive API documentation where you can:
- See all endpoints
- Try them out directly
- See request/response schemas

## Common Issues

### "Redis unavailable" warning

**This is normal!** The API works fine without Redis. Install Redis only if you need multi-instance scaling.

### "Failed to initialize PlaMol"

Set your API keys:
```bash
export GROQ_API_KEY="your_key"
export TAVILY_API_KEY="your_key"
```

### "Address already in use"

Port 8000 is taken. Either:
- Stop other server using port 8000
- Change port: `uvicorn main:app --port 8001`

## Next Steps

1. Read **README.md** for detailed documentation
2. Check **MIGRATION.md** if upgrading from v1
3. Review **SUMMARY.md** for architecture overview
4. Connect your frontend to the API

## API Overview

```
POST /api/v1/analyze        Start analysis
GET  /api/v1/stream/:id     Stream events (SSE)
GET  /api/v1/session/:id    Get results
GET  /api/v1/sessions       List sessions
GET  /health                Health check
```

## Example Workflow

```javascript
// 1. Start analysis
const response = await fetch('http://localhost:8000/api/v1/analyze', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    prompt: 'Analyze caffeine',
    agent_mode: 'single-agent'
  })
});
const { session_id } = await response.json();

// 2. Stream events
const eventSource = new EventSource(
  `http://localhost:8000/api/v1/stream/${session_id}`
);

eventSource.addEventListener('agent_thinking', (e) => {
  console.log('Agent:', JSON.parse(e.data));
});

eventSource.addEventListener('properties', (e) => {
  console.log('Properties:', JSON.parse(e.data));
});

eventSource.addEventListener('answer', (e) => {
  console.log('Answer:', JSON.parse(e.data));
});

eventSource.addEventListener('complete', () => {
  console.log('Done!');
  eventSource.close();
});

// 3. Or get results later
const results = await fetch(
  `http://localhost:8000/api/v1/session/${session_id}`
);
const session = await results.json();
console.log(session.result);
```

That's it! You're ready to use PlaMol API v2.

---

**Need help?** Check README.md or open an issue.

