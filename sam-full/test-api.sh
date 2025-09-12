#!/bin/bash

LOCALSTACK_ENDPOINT="http://localhost:4566"

# Get API ID from LocalStack
API_ID=$(aws apigateway get-rest-apis \
    --endpoint-url $LOCALSTACK_ENDPOINT \
    --query 'items[?name==`message-api`].id' \
    --output text)

if [ -z "$API_ID" ]; then
    echo "❌ API not found. Make sure you've run ./deploy.sh first"
    exit 1
fi

API_URL="$LOCALSTACK_ENDPOINT/restapis/$API_ID/dev/_user_request_/message"

echo "🧪 Testing API at: $API_URL"
echo ""

# Test 1: Valid message
echo "Test 1: Valid message"
curl -X POST $API_URL \
    -H "Content-Type: application/json" \
    -d '{"message": "Hello World!"}' \
    -w "\n\n"

# Test 2: Empty message
echo "Test 2: Empty message (should fail)"
curl -X POST $API_URL \
    -H "Content-Type: application/json" \
    -d '{"message": ""}' \
    -w "\n\n"

# Test 3: Missing message field
echo "Test 3: Missing message field (should fail)"
curl -X POST $API_URL \
    -H "Content-Type: application/json" \
    -d '{"data": "test"}' \
    -w "\n\n"

# Test 4: No body
echo "Test 4: No body (should fail)"
curl -X POST $API_URL \
    -H "Content-Type: application/json" \
    -w "\n\n"

echo "🎯 Testing completed!"