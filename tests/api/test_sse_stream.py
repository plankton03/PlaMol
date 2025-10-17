"""
Test SSE Streaming

Tests Server-Sent Events streaming with real-time event monitoring.
Uses raw HTTP streaming (no external dependencies required).
"""

import requests
import json
import sys
import time

API_BASE_URL = "http://localhost:8000"


def test_sse_streaming(prompt: str = "What is aspirin?", agent_mode: str = "single-agent"):
    """
    Test complete SSE streaming flow.
    
    Args:
        prompt: Query to analyze
        agent_mode: 'single-agent' or 'multi-agent'
    """
    print("\n" + "="*80)
    print(f"Testing SSE Streaming - {agent_mode.upper()}")
    print("="*80)
    print(f"Query: {prompt}")
    print("="*80 + "\n")
    
    # Step 1: Start analysis
    print("📤 Step 1: Starting analysis...")
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/analyze",
            json={"prompt": prompt, "agent_mode": agent_mode},
            timeout=120,  # Increased timeout for workflow
            proxies={"http": None, "https": None}  # Bypass any proxy
        )
        
        if not response.ok:
            print(f"❌ Failed to start analysis")
            print(f"   Status Code: {response.status_code}")
            print(f"   Response: {response.text}")
            print(f"   Headers: {dict(response.headers)}")
            return False
        
        result = response.json()
        session_id = result["session_id"]
        
        print(f"✅ Analysis started")
        print(f"   Session ID: {session_id}")
        print(f"   Status: {result['status']}\n")
        
    except Exception as e:
        print(f"❌ Error starting analysis: {e}")
        print(f"   Exception type: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        return False
    
    # Step 2: Connect to SSE stream
    print("📡 Step 2: Connecting to SSE stream...")
    print(f"   URL: {API_BASE_URL}/api/stream/{session_id}")
    print("-"*80 + "\n")
    
    try:
        response = requests.get(
            f"{API_BASE_URL}/api/stream/{session_id}",
            stream=True,
            headers={'Accept': 'text/event-stream'},
            timeout=300  # 5 min timeout
        )
        
        # Track events
        event_counts = {}
        start_time = time.time()
        current_event_type = None
        
        print("🔵 Streaming Events:\n")
        print("⏳ Waiting for events (this may take 1-2 minutes for multi-agent)...\n")
        
        # Parse SSE manually (no external dependencies)
        for line in response.iter_lines(decode_unicode=True, chunk_size=1):
            if not line:
                continue
            
            # Print raw line for debugging
            #print(f"[RAW] {line}")
            
            # Parse event type
            if line.startswith('event:'):
                current_event_type = line.split(':', 1)[1].strip()
                continue
                
            # Parse data
            if line.startswith('data:'):
                if not current_event_type:
                    continue
                    
                data_str = line.split(':', 1)[1].strip()
                event_type = current_event_type
                current_event_type = None  # Reset for next event
                
                event_counts[event_type] = event_counts.get(event_type, 0) + 1
                
                try:
                    data = json.loads(data_str)
                except:
                    data = {"raw": data_str}
                
                # Print each event as it arrives
                print(f"[{event_type}] ", end='', flush=True)
                
                # Display events based on type
                if event_type == "connected":
                    print(f"✅ Connected to stream")
                    
                elif event_type == "thinking_step":
                    content = data.get("content", "")
                    agent = data.get("agent", "")
                    print(f"\n💭 [{agent}] {content}")
                    
                elif event_type == "agent_start":
                    agent = data.get("agent", "")
                    model = data.get("model", "")
                    print(f"\n🚀 {agent} started (model: {model})")
                    print(f"   Response: ", end='', flush=True)
                    
                elif event_type == "llm_token":
                    token = data.get("token", "")
                    print(token, end='', flush=True)
                    
                elif event_type == "agent_complete":
                    agent = data.get("agent", "")
                    token_count = data.get("token_count", 0)
                    print(f"\n✅ {agent} completed ({token_count} tokens)")
                    
                elif event_type == "scientist_answer":
                    scientist_name = data.get("scientistName", "Unknown")
                    content = data.get("content", "")[:150]
                    print(f"\n👨‍🔬 {scientist_name}:")
                    print(f"   {content}...")
                    
                elif event_type == "knowledge_source":
                    query = data.get("query", "")[:60]
                    source = data.get("source", "Unknown")
                    relevance = data.get("relevance", 0)
                    print(f"\n📚 Knowledge Source (relevance: {relevance:.2f})")
                    print(f"   Query: {query}...")
                    print(f"   Source: {source}")
                    
                elif event_type == "molecular_properties":
                    smiles = data.get("smiles", "")
                    logp = data.get("logP", 0)
                    mw = data.get("molecularWeight", 0)
                    print(f"\n🧪 Molecular Properties:")
                    print(f"   SMILES: {smiles}")
                    print(f"   LogP: {logp}")
                    print(f"   MW: {mw}")
                    
                elif event_type == "final_answer":
                    content = data.get("content", "")
                    print(f"\n\n📝 Final Answer:")
                    print(f"{'='*80}")
                    print(content[:500] + ("..." if len(content) > 500 else ""))
                    print(f"{'='*80}")
                    
                elif event_type == "complete":
                    duration = time.time() - start_time
                    print(f"\n\n✅ Analysis Complete!")
                    print(f"   Duration: {duration:.2f}s")
                    break
                    
                elif event_type == "error":
                    message = data.get("message", "Unknown error")
                    print(f"\n❌ Error: {message}")
                    return False
                    
                elif event_type == "keepalive":
                    print(".", end='', flush=True)
        
        # Summary
        print("\n" + "="*80)
        print("Event Summary")
        print("="*80)
        for event_type, count in sorted(event_counts.items()):
            print(f"  {event_type}: {count}")
        
        total_duration = time.time() - start_time
        print(f"\n  Total Duration: {total_duration:.2f}s")
        print(f"  Total Events: {sum(event_counts.values())}")
        
        return True
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
        return False
    except Exception as e:
        print(f"\n❌ Streaming error: {e}")
        return False


if __name__ == "__main__":
    print("\n" + "="*80)
    print("SSE Streaming Tests")
    print("="*80)
    
    # Test multi-agent (functional)
    success = test_sse_streaming(
        prompt="What is the molecular formula of water?",
        agent_mode="multi-agent"
    )
    
    if success:
        print("\n✅ SSE streaming test passed!")
    else:
        print("\n❌ SSE streaming test failed")
    
    print()