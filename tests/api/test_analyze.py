"""
Test Analyze Endpoint

Tests the POST /api/analyze endpoint with different modes and queries.
"""

import requests
import json
import sys
import time

API_BASE_URL = "http://localhost:8000"


def test_analyze_single_agent():
    """Test analyze with single-agent mode."""
    print("\n" + "="*80)
    print("Testing Analyze Endpoint - Single Agent")
    print("="*80)
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/analyze",
            json={
                "prompt": "What is the molecular formula of water?",
                "agent_mode": "single-agent"
            },
            timeout=10
        )
        
        if response.ok:
            data = response.json()
            print(f"✅ Analysis started successfully")
            print(f"   Session ID: {data.get('session_id')}")
            print(f"   Status: {data.get('status')}")
            print(f"   Message: {data.get('message')}")
            return data.get('session_id')
        else:
            print(f"❌ Analyze failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def test_analyze_multi_agent():
    """Test analyze with multi-agent mode."""
    print("\n" + "="*80)
    print("Testing Analyze Endpoint - Multi Agent")
    print("="*80)
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/analyze",
            json={
                "prompt": "Can aspirin cross the blood-brain barrier?",
                "agent_mode": "multi-agent"
            },
            timeout=10
        )
        
        if response.ok:
            data = response.json()
            print(f"✅ Analysis started successfully")
            print(f"   Session ID: {data.get('session_id')}")
            print(f"   Status: {data.get('status')}")
            print(f"   Message: {data.get('message')}")
            return data.get('session_id')
        else:
            print(f"❌ Analyze failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def test_get_results(session_id: str, wait_time: int = 5):
    """Test getting results for a session."""
    print("\n" + "="*80)
    print(f"Testing Results Endpoint (waiting {wait_time}s for processing)")
    print("="*80)
    
    try:
        # Wait a bit for processing
        print(f"⏳ Waiting {wait_time}s for analysis to progress...")
        time.sleep(wait_time)
        
        response = requests.get(
            f"{API_BASE_URL}/api/results/{session_id}",
            timeout=10
        )
        
        if response.ok:
            data = response.json()
            print(f"✅ Results retrieved successfully")
            print(f"   Session ID: {data.get('id')}")
            print(f"   Status: {data.get('status')}")
            print(f"   Prompt: {data.get('prompt')[:50]}...")
            print(f"   Thinking Steps: {len(data.get('thinkingSteps', []))}")
            print(f"   Final Answer Length: {len(data.get('finalAnswer', ''))} chars")
            
            if data.get('scientistAnswers'):
                print(f"   Scientist Answers: {len(data.get('scientistAnswers', []))}")
            
            return True
        else:
            print(f"❌ Get results failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_list_sessions():
    """Test listing sessions."""
    print("\n" + "="*80)
    print("Testing Sessions List Endpoint")
    print("="*80)
    
    try:
        response = requests.get(f"{API_BASE_URL}/api/sessions", timeout=10)
        
        if response.ok:
            sessions = response.json()
            print(f"✅ Sessions retrieved successfully")
            print(f"   Total sessions: {len(sessions)}")
            
            if sessions:
                print(f"\n   Recent sessions:")
                for i, session in enumerate(sessions[:3], 1):
                    print(f"   {i}. {session.get('title', 'Untitled')}")
                    print(f"      ID: {session.get('id')}")
                    print(f"      Status: {session.get('status')}")
            
            return True
        else:
            print(f"❌ List sessions failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


if __name__ == "__main__":
    print("\n" + "="*80)
    print("API Analyze Endpoint Tests")
    print("="*80)
    
    # Test single-agent
    session_id_1 = test_analyze_single_agent()
    
    # Test multi-agent
    session_id_2 = test_analyze_multi_agent()
    
    # Test results
    if session_id_1:
        test_get_results(session_id_1, wait_time=3)
    
    # Test list sessions
    test_list_sessions()
    
    print("\n" + "="*80)
    print("Tests Complete")
    print("="*80)
    
    if session_id_1 or session_id_2:
        print("\n💡 To monitor these sessions, run:")
        if session_id_1:
            print(f"   curl -N http://localhost:8000/api/stream/{session_id_1}")
        if session_id_2:
            print(f"   curl -N http://localhost:8000/api/stream/{session_id_2}")
    
    print()

