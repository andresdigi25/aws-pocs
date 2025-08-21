#!/bin/bash

# Test script for local API Gateway
# Make sure to run: sam local start-api

echo "🚀 Testing AWS API Gateway with Lambda (Local)"

# Base URL
BASE_URL="http://localhost:3000"

echo ""
echo "1️⃣ Testing Health Check endpoint..."
echo "GET $BASE_URL/health"
curl -s "$BASE_URL/health" | jq '.'

echo ""
echo "2️⃣ Testing Mapping Data endpoint (all data)..."
echo "POST $BASE_URL/mapping"
curl -s -X POST "$BASE_URL/mapping" \
  -H "Content-Type: application/json" \
  -d '{}' | jq '.'

echo ""
echo "3️⃣ Testing Mapping Data with filters..."
echo "POST $BASE_URL/mapping (filtered by IC Channel)"
curl -s -X POST "$BASE_URL/mapping" \
  -H "Content-Type: application/json" \
  -d '{
    "filters": {
      "IC Channel": "Retail Pharmacy"
    },
    "page": 1,
    "page_size": 3
  }' | jq '.'

echo ""
echo "4️⃣ Testing Mapping Data with pagination..."
echo "POST $BASE_URL/mapping (page 2, size 2)"
curl -s -X POST "$BASE_URL/mapping" \
  -H "Content-Type: application/json" \
  -d '{
    "page": 2,
    "page_size": 2
  }' | jq '.'

echo ""
echo "✅ All tests completed!" 