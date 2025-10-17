# API Tests

Test scripts for the PlaMol FastAPI backend.

## Prerequisites

```bash
# Install test dependencies
pip install requests sseclient-py
```

## Running Tests

### Quick Health Check

```bash
cd tests/api
python3 test_health.py
```

This verifies the API server is running and responding.

### Test Analyze Endpoint

```bash
cd tests/api
python3 test_analyze.py
```

This tests:
- Single-agent analysis
- Multi-agent analysis
- Results retrieval
- Session listing

### Test SSE Streaming

```bash
cd tests/api
python3 test_sse_stream.py
```

This demonstrates real-time SSE event streaming:
- Shows all event types
- Displays LLM tokens as they arrive
- Shows thinking steps, scientist answers, etc.
- Provides event statistics

### Run All Tests

```bash
cd tests/api
python3 test_all.py
```

Runs the complete test suite.

## Test Files

- `test_health.py` - Health check and basic endpoints
- `test_analyze.py` - Analysis endpoint testing
- `test_sse_stream.py` - SSE streaming demonstration
- `test_all.py` - Complete test suite runner

## Example Output

### test_health.py
```
Testing Health Endpoint
================================================================================
✅ Health check passed
   Status: healthy
   Timestamp: 2025-01-12T14:30:52.123456
```

### test_sse_stream.py
```
Testing SSE Streaming - SINGLE-AGENT
================================================================================
Query: What is the molecular formula of water?
================================================================================

📤 Step 1: Starting analysis...
✅ Analysis started
   Session ID: a1b2c3d4-...

📡 Step 2: Connecting to SSE stream...

🔵 Streaming Events:

✅ Connected to stream
💭 [system] Initializing molecular analysis framework...
🚀 normalizer started (model: llama-3.1-8b-instant)
   Response: Based on the molecular structure...
✅ normalizer completed (234 tokens)

📝 Final Answer:
================================================================================
The molecular formula of water is H2O...
================================================================================

✅ Analysis Complete!
   Duration: 12.34s
```

## Manual cURL Tests

### Start Analysis
```bash
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Test query", "agent_mode": "single-agent"}'
```

### Stream Events
```bash
# Replace SESSION_ID with the one from above
curl -N http://localhost:8000/api/stream/SESSION_ID
```

### Get Results
```bash
curl http://localhost:8000/api/results/SESSION_ID | python3 -m json.tool
```

## Notes

- Tests require the API server to be running on port 8000
- SSE streaming test is interactive (shows real-time events)
- Multi-agent tests take 1-2 minutes to complete
- All tests are non-destructive (safe to run multiple times)

