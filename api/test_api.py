#!/usr/bin/env python3
"""
Manual Test Script for PlaMol API v2

Demonstrates the complete end-to-end flow:
1. Start analysis
2. Stream events in real-time
3. Get final results
"""

import asyncio
import json
import httpx
from datetime import datetime


API_BASE = "http://localhost:8000"


async def test_complete_flow():
    """Test the complete API flow."""
    print("=" * 80)
    print("PlaMol API v2 - End-to-End Test")
    print("=" * 80)
    print()
    
    async with httpx.AsyncClient(timeout=400.0) as client:
        
        # Step 1: Start analysis
        print("📝 Step 1: Starting analysis...")
        print("-" * 80)
        
        response = await client.post(
            f"{API_BASE}/api/v1/analyze",
            json={
                "prompt": "Analyze the molecular structure and properties of aspirin",
                "agent_mode": "single-agent"
            }
        )
        
        if response.status_code != 200:
            print(f"❌ Failed to start analysis: {response.text}")
            return
        
        data = response.json()
        session_id = data["session_id"]
        
        print(f"✅ Analysis started!")
        print(f"   Session ID: {session_id}")
        print(f"   Status: {data['status']}")
        print(f"   Message: {data['message']}")
        print()
        
        # Step 2: Stream events
        print("🔄 Step 2: Streaming events...")
        print("-" * 80)
        
        event_count = 0
        
        async with client.stream("GET", f"{API_BASE}/api/v1/stream/{session_id}") as stream_response:
            if stream_response.status_code != 200:
                print(f"❌ Failed to connect to stream: {stream_response.text}")
                return
            
            async for line in stream_response.aiter_lines():
                if not line:
                    continue
                
                # Parse SSE format
                if line.startswith("event:"):
                    event_type = line.split(":", 1)[1].strip()
                elif line.startswith("data:"):
                    event_data = line.split(":", 1)[1].strip()
                    
                    try:
                        data = json.loads(event_data)
                        event_count += 1
                        
                        # Print event based on type
                        timestamp = data.get("timestamp", datetime.utcnow().isoformat())
                        time_str = timestamp.split("T")[1].split(".")[0]
                        
                        if event_type == "connected":
                            print(f"[{time_str}] 🔗 Connected to stream")
                        
                        elif event_type == "agent_thinking":
                            agent = data.get("agent", "system")
                            message = data.get("message", "")
                            print(f"[{time_str}] 🤔 [{agent}] {message}")
                        
                        elif event_type == "llm_token":
                            agent = data.get("agent", "unknown")
                            text = data.get("text", "")
                            print(f"[{time_str}] 💬 [{agent}] {text}", end="", flush=True)
                        
                        elif event_type == "properties":
                            print(f"[{time_str}] 🧪 Molecular Properties:")
                            print(f"           SMILES: {data.get('smiles', 'N/A')}")
                            print(f"           Formula: {data.get('molecular_formula', 'N/A')}")
                            print(f"           MW: {data.get('molecular_weight', 'N/A')}")
                            print(f"           LogP: {data.get('log_p', 'N/A')}")
                        
                        elif event_type == "knowledge":
                            query = data.get("query", "")[:60]
                            source = data.get("source", "Unknown")
                            print(f"[{time_str}] 📚 Knowledge: {query}... (from {source})")
                        
                        elif event_type == "answer":
                            content = data.get("content", "")[:100]
                            print(f"[{time_str}] 💡 Final Answer: {content}...")
                        
                        elif event_type == "complete":
                            print(f"[{time_str}] ✅ Analysis complete!")
                            break
                        
                        elif event_type == "error":
                            message = data.get("message", "Unknown error")
                            print(f"[{time_str}] ❌ Error: {message}")
                            break
                        
                        elif event_type == "keepalive":
                            print(f"[{time_str}] ⏱️  Keepalive")
                    
                    except json.JSONDecodeError:
                        pass
        
        print()
        print(f"📊 Total events received: {event_count}")
        print()
        
        # Step 3: Get final results
        print("📋 Step 3: Fetching final results...")
        print("-" * 80)
        
        response = await client.get(f"{API_BASE}/api/v1/session/{session_id}")
        
        if response.status_code != 200:
            print(f"❌ Failed to get session: {response.text}")
            return
        
        session = response.json()
        
        print(f"✅ Session retrieved!")
        print(f"   ID: {session['id']}")
        print(f"   Status: {session['status']}")
        print(f"   Prompt: {session['prompt']}")
        print(f"   Agent Mode: {session['agent_mode']}")
        print(f"   Created: {session['created_at']}")
        print(f"   Completed: {session['completed_at']}")
        print()
        
        if session.get('result'):
            result = session['result']
            print("📊 Results Summary:")
            print(f"   Thinking Steps: {len(result.get('thinking_steps', []))}")
            print(f"   Knowledge Items: {len(result.get('knowledge', []))}")
            print(f"   Has Properties: {'Yes' if result.get('properties') else 'No'}")
            print(f"   Final Answer Length: {len(result.get('final_answer', ''))} chars")
            print()
            
            if result.get('properties'):
                print("🧪 Molecular Properties:")
                props = result['properties']
                for key, value in props.items():
                    print(f"   {key}: {value}")
                print()
            
            if result.get('final_answer'):
                answer = result['final_answer']
                print("💡 Final Answer Preview:")
                print(f"   {answer[:200]}...")
                print()
        
        print("=" * 80)
        print("✅ Test completed successfully!")
        print("=" * 80)


async def test_health():
    """Test health endpoint."""
    print("🏥 Testing health endpoint...")
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_BASE}/health")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Server healthy!")
            print(f"   Status: {data['status']}")
            print(f"   Database: {data['database']}")
            print(f"   Redis: {data['redis']}")
        else:
            print(f"❌ Health check failed: {response.text}")
    
    print()


async def test_sessions_list():
    """Test sessions list endpoint."""
    print("📋 Testing sessions list...")
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_BASE}/api/v1/sessions?limit=5")
        
        if response.status_code == 200:
            sessions = response.json()
            print(f"✅ Found {len(sessions)} recent sessions")
            
            for i, session in enumerate(sessions[:3], 1):
                print(f"   {i}. {session['id'][:8]}... - {session['status']} - {session['prompt'][:40]}...")
        else:
            print(f"❌ Failed to get sessions: {response.text}")
    
    print()


async def main():
    """Main test runner."""
    print()
    
    # Test health first
    await test_health()
    
    # Test sessions list
    await test_sessions_list()
    
    # Run complete flow test
    await test_complete_flow()


if __name__ == "__main__":
    asyncio.run(main())

