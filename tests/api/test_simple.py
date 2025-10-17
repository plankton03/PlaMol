"""
Simple API Test

Minimal test to diagnose endpoint issues.
"""

import requests
import time

API_BASE_URL = "http://localhost:8000"


def test_health_simple():
    """Test health endpoint."""
    print("Testing /health...")
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        print(f"✅ Health: {response.json()}")
        return True
    except Exception as e:
        print(f"❌ Health failed: {e}")
        return False


def test_analyze_simple():
    """Test analyze endpoint with short timeout."""
    print("\nTesting /api/analyze...")
    print("Sending POST request...")
    
    start = time.time()
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/analyze",
            json={"prompt": "test", "agent_mode": "single-agent"},
            timeout=5,  # Short timeout to see if it responds quickly
            proxies={"http": None, "https": None}
        )
        
        elapsed = time.time() - start
        print(f"✅ Response in {elapsed:.2f}s")
        print(f"   Status: {response.status_code}")
        print(f"   Body: {response.text}")
        return True
        
    except requests.exceptions.Timeout:
        elapsed = time.time() - start
        print(f"❌ Timeout after {elapsed:.2f}s - endpoint is blocking!")
        print("   The endpoint should return immediately with session_id")
        print("   This suggests the database or background task isn't working async")
        return False
        
    except Exception as e:
        elapsed = time.time() - start
        print(f"❌ Error after {elapsed:.2f}s: {e}")
        return False


if __name__ == "__main__":
    print("="*80)
    print("Simple API Diagnostic Test")
    print("="*80 + "\n")
    
    test_health_simple()
    test_analyze_simple()
    
    print("\n" + "="*80)

