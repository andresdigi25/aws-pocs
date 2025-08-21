#!/bin/bash

echo "Testing the CSV reader and metrics APIs..."

# Wait for LocalStack to be ready
echo "Waiting for LocalStack to be ready..."
sleep 5

# Test the CSV Lambda function directly
echo "====== Testing CSV Processing (Direct Lambda) ======"
curl -X POST "http://localhost:4566/2015-03-31/functions/csv-reader/invocations" \
  -H "Content-Type: application/json" \
  -d '{}' | jq .

echo -e "\n====== Testing CSV Processing (API Gateway) ======"
# Get the API ID dynamically
API_ID=$(aws --endpoint-url=http://localhost:4566 apigateway get-rest-apis --region us-east-1 --query 'items[0].id' --output text)
echo "API ID: $API_ID"

# Get the API Key from the usage plan associated with this API
CURRENT_USAGE_PLAN_ID=$(aws --endpoint-url=http://localhost:4566 apigateway get-usage-plans --region us-east-1 --query "items[?apiStages[0].apiId=='$API_ID'].id" --output text)
API_KEY_VALUE=$(aws --endpoint-url=http://localhost:4566 apigateway get-usage-plan-keys --usage-plan-id $CURRENT_USAGE_PLAN_ID --region us-east-1 --query 'items[0].value' --output text)
echo "API Key: ${API_KEY_VALUE:0:20}..."

if [ "$API_ID" != "None" ] && [ "$API_ID" != "" ] && [ "$API_KEY_VALUE" != "None" ] && [ "$API_KEY_VALUE" != "" ]; then
  echo "Testing with API Key:"
  curl -X POST "http://localhost:4566/restapis/$API_ID/prod/_user_request_/csv" \
    -H "Content-Type: application/json" \
    -H "x-api-key: $API_KEY_VALUE" \
    -d '{}' | jq .
    
  echo -e "\nTesting without API Key (should fail):"
  curl -X POST "http://localhost:4566/restapis/$API_ID/prod/_user_request_/csv" \
    -H "Content-Type: application/json" \
    -d '{}' | jq .
else
  echo "No API Gateway or API Key found. Run ./deploy.sh first."
fi

echo -e "\n====== Waiting for metrics to be collected ======"
sleep 3

echo -e "\n====== Testing Metrics Query (Direct Lambda) ======"
curl -X POST "http://localhost:4566/2015-03-31/functions/metrics-query/invocations" \
  -H "Content-Type: application/json" \
  -d '{}' | jq .

echo -e "\n====== Testing Metrics Query (API Gateway) ======"
if [ "$API_ID" != "None" ] && [ "$API_ID" != "" ] && [ "$API_KEY_VALUE" != "None" ] && [ "$API_KEY_VALUE" != "" ]; then
  echo "Testing with API Key:"
  curl -X GET "http://localhost:4566/restapis/$API_ID/prod/_user_request_/metrics" \
    -H "Content-Type: application/json" \
    -H "x-api-key: $API_KEY_VALUE" | jq .
    
  echo -e "\nTesting without API Key (should fail):"
  curl -X GET "http://localhost:4566/restapis/$API_ID/prod/_user_request_/metrics" \
    -H "Content-Type: application/json" | jq .
else
  echo "No API Gateway or API Key found. Run ./deploy.sh first."
fi

echo -e "\n====== Testing Multiple CSV Requests to Generate More Metrics ======"
echo "Making 3 more CSV requests to generate more data..."
for i in {1..3}; do
  echo "Request $i:"
  curl -s -X POST "http://localhost:4566/2015-03-31/functions/csv-reader/invocations" \
    -H "Content-Type: application/json" \
    -d '{}' | jq '.body | fromjson | {total_rows, statistics}'
  sleep 1
done

echo -e "\n====== Final Metrics Query ======"
curl -X POST "http://localhost:4566/2015-03-31/functions/metrics-query/invocations" \
  -H "Content-Type: application/json" \
  -d '{}' | jq '.body | fromjson | {summary, metrics}'