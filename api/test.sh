#!/bin/bash
#
# Quick Test Script for PlaMol API v2
# Usage: ./test.sh
#

set -e

API_BASE="http://localhost:8000"

echo "================================================================================"
echo "PlaMol API v2 - Quick Test"
echo "================================================================================"
echo ""

# Test 1: Health check
echo "🏥 Testing health endpoint..."
echo "--------------------------------------------------------------------------------"
curl -s ${API_BASE}/health | jq
echo ""

# Test 2: Start analysis
echo "📝 Starting analysis..."
echo "--------------------------------------------------------------------------------"
RESPONSE=$(curl -s -X POST ${API_BASE}/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Analyze caffeine molecular structure",
    "agent_mode": "single-agent"
  }')

echo "$RESPONSE" | jq

SESSION_ID=$(echo "$RESPONSE" | jq -r '.session_id')
echo ""
echo "✅ Session ID: $SESSION_ID"
echo ""

# Test 3: Stream events
echo "🔄 Streaming events (press Ctrl+C when complete)..."
echo "--------------------------------------------------------------------------------"
curl -N ${API_BASE}/api/v1/stream/${SESSION_ID}
echo ""

# Test 4: Get final results
echo ""
echo "📋 Fetching final results..."
echo "--------------------------------------------------------------------------------"
curl -s ${API_BASE}/api/v1/session/${SESSION_ID} | jq '.result.properties, .result.final_answer[:200]'
echo ""

# Test 5: List sessions
echo ""
echo "📋 Recent sessions..."
echo "--------------------------------------------------------------------------------"
curl -s "${API_BASE}/api/v1/sessions?limit=3" | jq '[.[] | {id: .id[:8], status: .status, prompt: .prompt[:40]}]'
echo ""

echo "================================================================================"
echo "✅ Tests completed!"
echo "================================================================================"

