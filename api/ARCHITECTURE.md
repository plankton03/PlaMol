# PlaMol API v2 - Architecture Documentation

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              CLIENT (Frontend)                           │
│  ┌──────────────┐  ┌──────────────────────────┐  ┌──────────────────┐  │
│  │   Submit     │  │      SSE Stream          │  │   Get Results    │  │
│  │   Query      │  │   (Real-time events)     │  │   (On demand)    │  │
│  └──────┬───────┘  └────────┬─────────────────┘  └────────┬─────────┘  │
└─────────┼──────────────────┼────────────────────────────┼─────────────┘
          │                  │                            │
          │ POST             │ SSE                        │ GET
          │ /analyze         │ /stream/:id                │ /session/:id
          │                  │                            │
┌─────────┼──────────────────┼────────────────────────────┼─────────────┐
│         ↓                  ↑                            ↑              │
│  ┌────────────────────────────────────────────────────────────────┐   │
│  │                    FastAPI Application                          │   │
│  │                                                                  │   │
│  │  ┌──────────────┐  ┌────────────────┐  ┌────────────────────┐  │   │
│  │  │   Analyze    │  │  Stream Events │  │   Get Session      │  │   │
│  │  │   Endpoint   │  │    Endpoint    │  │    Endpoint        │  │   │
│  │  └──────┬───────┘  └────────┬───────┘  └────────┬───────────┘  │   │
│  │         │                   │                    │              │   │
│  │         │ Creates           │ Subscribes         │ Queries      │   │
│  │         ↓                   ↓                    ↓              │   │
│  │  ┌──────────────┐  ┌────────────────┐  ┌────────────────────┐  │   │
│  │  │ Background   │  │  Event         │  │   Database         │  │   │
│  │  │ Task Queue   │  │  Subscriber    │  │   (SQLite)         │  │   │
│  │  └──────┬───────┘  └────────┬───────┘  └────────────────────┘  │   │
│  └─────────┼──────────────────┼────────────────────────────────────┘   │
│            │                  │                                         │
│    FASTAPI │LAYER             │                                         │
└────────────┼──────────────────┼─────────────────────────────────────────┘
             │                  │
┌────────────┼──────────────────┼─────────────────────────────────────────┐
│            ↓                  ↑                                          │
│     ┌────────────────────────────────────┐                              │
│     │      EVENT LAYER (Redis)           │                              │
│     │  ┌──────────────┐  ┌─────────────┐ │                              │
│     │  │   Publisher  │  │  Subscriber │ │                              │
│     │  │   (Pub/Sub)  │→ │  (Pub/Sub)  │ │                              │
│     │  └──────────────┘  └─────────────┘ │                              │
│     │                                     │                              │
│     │  Fallback: In-Memory Queues        │                              │
│     └────────────────────────────────────┘                              │
│                      ↑                                                   │
│              Publishes events                                           │
│                      │                                                   │
│     ┌────────────────┴──────────────────────────────────────┐           │
│     │              WORKFLOW LAYER                            │           │
│     │                                                         │           │
│     │  ┌─────────────────────────────────────────────────┐   │           │
│     │  │         PlaMol Workflow Orchestrator            │   │           │
│     │  │                                                  │   │           │
│     │  │  1. Normalizer Agent                            │   │           │
│     │  │     ↓                                            │   │           │
│     │  │  2. Structural Analyzer                         │   │           │
│     │  │     ↓                                            │   │           │
│     │  │  3. Questioner Agent                            │   │           │
│     │  │     ↓                                            │   │           │
│     │  │  4. Scientist Node (1-3 scientists)             │   │           │
│     │  │     ↓                                            │   │           │
│     │  │  5. Chief Scientist Agent                       │   │           │
│     │  │     ↓                                            │   │           │
│     │  │  6. Decision: Continue or Complete?             │   │           │
│     │  │                                                  │   │           │
│     │  └─────────────────────────────────────────────────┘   │           │
│     │            ↑                                            │           │
│     │      Each agent publishes events                       │           │
│     └────────────────────────────────────────────────────────┘           │
└──────────────────────────────────────────────────────────────────────────┘
```

## Request Flow

### 1. Start Analysis

```
Client                FastAPI              Database           Background Task
  │                      │                    │                      │
  ├─POST /analyze────────>│                    │                      │
  │                      ├─Create session──────>│                      │
  │                      │<──session created───┤                      │
  │                      ├─Add task───────────────────────────────────>│
  │<──session_id─────────┤                    │                      │
  │                      │                    │                      │
                         │                    │                      │
                         │                    │    ┌─Run workflow────┤
                         │                    │    │                 │
                         │                    │    └─Publish events──┘
```

### 2. Stream Events

```
Client                FastAPI              Redis/Queue         Background Task
  │                      │                    │                      │
  ├─GET /stream/:id──────>│                    │                      │
  │                      ├─Subscribe───────────>│                      │
  │                      │                    │                      │
  │<──SSE: connected─────┤                    │                      │
  │                      │                    │<──event──────────────┤
  │<──SSE: thinking──────┤<───event───────────┤                      │
  │<──SSE: properties────┤<───event───────────┤                      │
  │<──SSE: knowledge─────┤<───event───────────┤                      │
  │<──SSE: answer────────┤<───event───────────┤                      │
  │<──SSE: complete──────┤<───event───────────┤                      │
  │                      ├─Unsubscribe────────>│                      │
  │                      │                    │                      │
```

### 3. Get Results

```
Client                FastAPI              Database
  │                      │                    │
  ├─GET /session/:id─────>│                    │
  │                      ├─Query session───────>│
  │                      │<──session data──────┤
  │<──results────────────┤                    │
  │                      │                    │
```

## Component Details

### main.py (FastAPI Application)

**Responsibilities:**
- Handle HTTP requests
- Route to appropriate handlers
- Manage CORS
- Lifespan management (startup/shutdown)

**Key Functions:**
- `analyze()` - Start new analysis
- `stream_events()` - SSE streaming
- `get_session_details()` - Retrieve results
- `run_analysis_task()` - Background workflow execution

### database.py (Data Layer)

**Responsibilities:**
- Async SQLite operations
- Session CRUD operations
- JSON result serialization

**Schema:**
```sql
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    prompt TEXT NOT NULL,
    agent_mode TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    created_at DATETIME,
    completed_at DATETIME,
    result TEXT,  -- JSON blob
    error_message TEXT
);
```

### events.py (Event System)

**Responsibilities:**
- Redis connection management
- Pub/sub event handling
- Automatic fallback to in-memory

**Components:**
- `EventPublisher` - Publish events to channel
- `EventSubscriber` - Subscribe to channel events
- In-memory queue fallback

### workflow.py (PlaMol Integration)

**Responsibilities:**
- Wrap PlaMol workflow
- Create agent streaming handlers
- Publish events during execution
- Handle workflow errors

**Flow:**
1. Initialize agents with streaming handlers
2. Build LangGraph workflow
3. Execute with timeout
4. Extract and publish results

### models.py (Data Models)

**Pydantic Models:**
- `AnalyzeRequest` - Request schema
- `AnalyzeResponse` - Response schema
- `SessionResponse` - Session data schema
- `SessionListItem` - Session list item
- `EventBase` - Event structure

## Event Flow

```
Workflow Agent             EventPublisher        Redis/Queue          SSE Client
     │                          │                    │                    │
     ├─Agent starts─────────────>│                    │                    │
     │                          ├─Publish────────────>│                    │
     │                          │                    ├────────────────────>│
     │                          │                    │                    │
     ├─Token generated──────────>│                    │                    │
     │                          ├─Publish────────────>│                    │
     │                          │                    ├────────────────────>│
     │                          │                    │                    │
     ├─Agent completes──────────>│                    │                    │
     │                          ├─Publish────────────>│                    │
     │                          │                    ├────────────────────>│
     │                          │                    │                    │
```

## Database Design

### Sessions Table

```
┌───────────────────────────────────────────────────────────────┐
│                         sessions                               │
├───────────────────────────────────────────────────────────────┤
│ id (TEXT, PK)              "123e4567-e89b-12d3-..."            │
│ prompt (TEXT)              "Analyze aspirin"                   │
│ agent_mode (TEXT)          "multi-agent"                       │
│ status (TEXT)              "completed"                         │
│ created_at (DATETIME)      2025-10-12 10:30:00                │
│ completed_at (DATETIME)    2025-10-12 10:31:30                │
│ result (TEXT/JSON)         {                                   │
│                              "thinking_steps": [...],          │
│                              "properties": {...},              │
│                              "knowledge": [...],               │
│                              "final_answer": "..."             │
│                            }                                   │
│ error_message (TEXT)       NULL                                │
└───────────────────────────────────────────────────────────────┘
```

**Benefits of Single JSON Blob:**
- Simple schema (no joins)
- Easy to backup/restore
- Flexible structure (can add fields)
- Fast queries (one SELECT)

**Trade-offs:**
- Can't efficiently query inside JSON
- No referential integrity for nested data
- Larger row size

**When to change:** If you need complex queries on nested data (e.g., "find all sessions with LogP > 3"), migrate to normalized schema.

## Scalability Considerations

### Single Instance (Current)

```
┌─────────────────┐
│   FastAPI App   │
│   + Database    │
│   + In-Memory   │
└─────────────────┘
```

**Limits:**
- ~10 concurrent workflows
- Single point of failure
- Memory-bound

### With Redis (Horizontal Scaling)

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│ FastAPI #1  │     │ FastAPI #2  │     │ FastAPI #3  │
└──────┬──────┘     └──────┬──────┘     └──────┬──────┘
       │                   │                   │
       └───────────────────┼───────────────────┘
                           │
                    ┌──────┴──────┐
                    │    Redis    │
                    │   Pub/Sub   │
                    └──────┬──────┘
                           │
                    ┌──────┴──────┐
                    │  PostgreSQL │
                    │  (shared DB)│
                    └─────────────┘
```

**Benefits:**
- 50+ concurrent workflows
- No single point of failure
- Can add instances dynamically

**Requirements:**
- Redis for event distribution
- Shared database (PostgreSQL)
- Load balancer

## Error Handling

```
Error Location          Handler                     Result
──────────────────────────────────────────────────────────────────
Workflow timeout        asyncio.wait_for()          error event + DB update
Agent failure           try/except in workflow      error event + partial results
Database error          try/except in endpoints     HTTP 500 + log
Redis unavailable       init_redis()                Fallback to in-memory
Queue full             asyncio.wait_for()           Drop event (pub/sub is lossy)
Invalid request        Pydantic validation          HTTP 422
Session not found      get_session() check          HTTP 404
```

## Security Considerations

**Current State (PoC):**
- ❌ No authentication
- ❌ No rate limiting
- ❌ No input sanitization (beyond Pydantic)
- ✅ CORS properly configured
- ✅ No SQL injection (ORM)

**For Production:**
1. Add JWT authentication
2. Add rate limiting (per IP, per user)
3. Add input validation/sanitization
4. Add API key for programmatic access
5. Add audit logging
6. Add HTTPS enforcement
7. Add CSP headers

## Monitoring & Observability

**Currently Missing:**
- Metrics (response times, error rates)
- Structured logging
- Distributed tracing
- Health check depth

**Recommended Additions:**
- Prometheus metrics
- Structured JSON logging
- OpenTelemetry tracing
- Detailed health checks (DB, Redis, PlaMol)

## Performance Optimization

**Current Performance:**
- Request latency: ~50-100ms
- Workflow time: 30-120s
- Memory per session: ~100MB

**Optimization Opportunities:**
1. Cache common molecules (Redis)
2. Pre-warm agent models
3. Batch similar queries
4. Optimize PlaMol agents
5. Use connection pooling
6. Add CDN for static assets

## Deployment Checklist

- [ ] Set environment variables
- [ ] Install dependencies
- [ ] Initialize database
- [ ] (Optional) Start Redis
- [ ] Start API server
- [ ] Verify health check
- [ ] Run test suite
- [ ] Configure monitoring
- [ ] Set up backups
- [ ] Configure logging
- [ ] Add SSL certificate
- [ ] Set up reverse proxy

---

*For implementation details, see individual file documentation.*

