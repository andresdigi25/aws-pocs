#!/bin/bash
set -e

API_ID="tl8gp5gwa0"  # Replace with your actual API ID if different
STAGE="local"
API_URL="http://localhost:4566/_aws/execute-api/$API_ID/$STAGE"

# Health endpoint
echo "Testing /health endpoint:"
curl -s $API_URL/health | jq

# Mapping endpoint (POST)
echo "Testing /mapping endpoint (POST):"
curl -s -X POST $API_URL/mapping | jq

# CloudWatch endpoint
echo "Testing /cloudwatch endpoint:"
curl -s $API_URL/cloudwatch | jq 