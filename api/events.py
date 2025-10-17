"""
Event System for PlaMol API v2

Redis pub/sub with automatic in-memory fallback if Redis is unavailable.
"""

import json
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime
from collections import defaultdict


# =============================================================================
# REDIS CONNECTION
# =============================================================================

redis_client: Optional[Any] = None
use_redis = False

async def init_redis() -> bool:
    """Initialize Redis connection. Returns True if successful."""
    global redis_client, use_redis
    
    try:
        import redis.asyncio as aioredis
        redis_client = await aioredis.from_url(
            "redis://localhost:6379",
            decode_responses=True,
            socket_connect_timeout=2
        )
        # Test connection
        await redis_client.ping()
        use_redis = True
        print("✅ Redis connected - using Redis pub/sub for events")
        return True
    except Exception as e:
        redis_client = None
        use_redis = False
        print(f"⚠️  Redis unavailable ({e}) - using in-memory fallback")
        return False


async def close_redis():
    """Close Redis connection."""
    global redis_client
    if redis_client:
        await redis_client.close()


# =============================================================================
# IN-MEMORY FALLBACK
# =============================================================================

# Dictionary of session_id -> asyncio.Queue
memory_queues: Dict[str, asyncio.Queue] = {}


def get_memory_queue(session_id: str) -> asyncio.Queue:
    """Get or create in-memory queue for session."""
    if session_id not in memory_queues:
        memory_queues[session_id] = asyncio.Queue(maxsize=1000)
    return memory_queues[session_id]


def cleanup_memory_queue(session_id: str):
    """Clean up in-memory queue for session."""
    if session_id in memory_queues:
        del memory_queues[session_id]


# =============================================================================
# EVENT PUBLISHER
# =============================================================================

class EventPublisher:
    """Publishes events to Redis or in-memory queue."""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.channel = f"session:{session_id}"
    
    async def publish(self, event_type: str, data: Dict[str, Any]):
        """Publish an event."""
        event = {
            "event": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "data": data
        }
        
        try:
            if use_redis and redis_client:
                # Publish to Redis
                await redis_client.publish(
                    self.channel,
                    json.dumps(event)
                )
            else:
                # Fallback to in-memory queue
                queue = get_memory_queue(self.session_id)
                try:
                    await asyncio.wait_for(
                        queue.put(event),
                        timeout=1.0
                    )
                except asyncio.TimeoutError:
                    # Queue full, drop event
                    pass
        except Exception as e:
            print(f"Error publishing event: {e}")


# =============================================================================
# EVENT SUBSCRIBER
# =============================================================================

class EventSubscriber:
    """Subscribes to events from Redis or in-memory queue."""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.channel = f"session:{session_id}"
        self.pubsub = None
    
    async def subscribe(self):
        """Subscribe to event stream. Returns async generator of events."""
        if use_redis and redis_client:
            # Use Redis pub/sub
            async for event in self._subscribe_redis():
                yield event
        else:
            # Use in-memory queue
            async for event in self._subscribe_memory():
                yield event
    
    async def _subscribe_redis(self):
        """Subscribe to Redis channel."""
        self.pubsub = redis_client.pubsub()
        await self.pubsub.subscribe(self.channel)
        
        try:
            async for message in self.pubsub.listen():
                if message["type"] == "message":
                    try:
                        event = json.loads(message["data"])
                        yield event
                        
                        # Stop on complete or error
                        if event.get("event") in ["complete", "error"]:
                            break
                    except json.JSONDecodeError:
                        pass
        finally:
            await self.pubsub.unsubscribe(self.channel)
            await self.pubsub.close()
    
    async def _subscribe_memory(self):
        """Subscribe to in-memory queue."""
        queue = get_memory_queue(self.session_id)
        
        try:
            while True:
                try:
                    # Wait for event with timeout for keepalive
                    event = await asyncio.wait_for(queue.get(), timeout=30.0)
                    yield event
                    
                    # Stop on complete or error
                    if event.get("event") in ["complete", "error"]:
                        break
                        
                except asyncio.TimeoutError:
                    # Send keepalive
                    yield {
                        "event": "keepalive",
                        "timestamp": datetime.utcnow().isoformat(),
                        "data": {}
                    }
        finally:
            cleanup_memory_queue(self.session_id)


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

async def publish_event(session_id: str, event_type: str, data: Dict[str, Any]):
    """Helper to publish an event quickly."""
    publisher = EventPublisher(session_id)
    await publisher.publish(event_type, data)

