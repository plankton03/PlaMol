"""
Complete API Test Suite

Runs all API tests in sequence.
"""

import subprocess
import sys
from pathlib import Path

# Get test directory
TEST_DIR = Path(__file__).parent


def run_test(test_file: str, description: str) -> bool:
    """Run a test file and return success status."""
    print("\n" + "="*80)
    print(f"Running: {description}")
    print("="*80)
    
    test_path = TEST_DIR / test_file
    
    if not test_path.exists():
        print(f"❌ Test file not found: {test_file}")
        return False
    
    try:
        result = subprocess.run(
            [sys.executable, str(test_path)],
            cwd=TEST_DIR,
            capture_output=False,
            text=True
        )
        
        return result.returncode == 0
        
    except Exception as e:
        print(f"❌ Error running test: {e}")
        return False


def main():
    """Run all tests."""
    print("\n" + "="*80)
    print("🧪 PlaMol API - Complete Test Suite")
    print("="*80)
    print("\nThis will test all API endpoints and SSE streaming.")
    print("Make sure the API server is running on http://localhost:8000")
    print("="*80)
    
    input("\nPress Enter to continue...")
    
    tests = [
        ("test_health.py", "Health & Basic Endpoints"),
        ("test_analyze.py", "Analyze Endpoint"),
        ("test_sse_stream.py", "SSE Streaming (interactive)"),
    ]
    
    results = []
    
    for test_file, description in tests:
        success = run_test(test_file, description)
        results.append((description, success))
    
    # Final summary
    print("\n" + "="*80)
    print("Test Suite Summary")
    print("="*80)
    
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    all_passed = all(result[1] for result in results)
    
    if all_passed:
        print("\n✅ All tests passed!")
        print("\n💡 API is working correctly and ready for frontend integration!")
        return 0
    else:
        print("\n❌ Some tests failed")
        print("\n💡 Check the output above for details")
        return 1


if __name__ == "__main__":
    sys.exit(main())

