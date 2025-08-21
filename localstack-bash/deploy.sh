#!/bin/bash

# LocalStack endpoint
LOCALSTACK_ENDPOINT="http://localhost:4566"

echo "Deploying Lambda function and API Gateway..."

# Create Lambda functions
echo "Creating CSV reader Lambda function..."
cd lambda
zip -r lambda_function.zip lambda_function.py
cd ..

aws --endpoint-url=$LOCALSTACK_ENDPOINT lambda create-function \
  --function-name csv-reader \
  --runtime python3.9 \
  --role arn:aws:iam::000000000000:role/lambda-role \
  --handler lambda_function.lambda_handler \
  --zip-file fileb://lambda/lambda_function.zip \
  --timeout 30 \
  --region us-east-1

echo "Creating metrics query Lambda function..."
cd lambda
zip -r metrics_query_function.zip metrics_query_function.py
cd ..

aws --endpoint-url=$LOCALSTACK_ENDPOINT lambda create-function \
  --function-name metrics-query \
  --runtime python3.9 \
  --role arn:aws:iam::000000000000:role/lambda-role \
  --handler metrics_query_function.lambda_handler \
  --zip-file fileb://lambda/metrics_query_function.zip \
  --timeout 30 \
  --region us-east-1

# Create API Gateway
echo "Creating API Gateway..."
API_ID=$(aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway create-rest-api \
  --name csv-reader-api \
  --region us-east-1 \
  --query 'id' \
  --output text)

echo "API Gateway ID: $API_ID"

# Get root resource ID
ROOT_RESOURCE_ID=$(aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway get-resources \
  --rest-api-id $API_ID \
  --region us-east-1 \
  --query 'items[0].id' \
  --output text)

echo "Root Resource ID: $ROOT_RESOURCE_ID"

# Create CSV resource
CSV_RESOURCE_ID=$(aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway create-resource \
  --rest-api-id $API_ID \
  --parent-id $ROOT_RESOURCE_ID \
  --path-part csv \
  --region us-east-1 \
  --query 'id' \
  --output text)

echo "CSV Resource ID: $CSV_RESOURCE_ID"

# Create POST method for CSV (with API Key required)
aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway put-method \
  --rest-api-id $API_ID \
  --resource-id $CSV_RESOURCE_ID \
  --http-method POST \
  --authorization-type NONE \
  --api-key-required \
  --region us-east-1

# Set up integration for CSV
aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway put-integration \
  --rest-api-id $API_ID \
  --resource-id $CSV_RESOURCE_ID \
  --http-method POST \
  --type AWS_PROXY \
  --integration-http-method POST \
  --uri "arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/arn:aws:lambda:us-east-1:000000000000:function:csv-reader/invocations" \
  --region us-east-1

# Create metrics resource
METRICS_RESOURCE_ID=$(aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway create-resource \
  --rest-api-id $API_ID \
  --parent-id $ROOT_RESOURCE_ID \
  --path-part metrics \
  --region us-east-1 \
  --query 'id' \
  --output text)

echo "Metrics Resource ID: $METRICS_RESOURCE_ID"

# Create GET method for metrics (with API Key required)
aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway put-method \
  --rest-api-id $API_ID \
  --resource-id $METRICS_RESOURCE_ID \
  --http-method GET \
  --authorization-type NONE \
  --api-key-required \
  --region us-east-1

# Set up integration for metrics
aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway put-integration \
  --rest-api-id $API_ID \
  --resource-id $METRICS_RESOURCE_ID \
  --http-method GET \
  --type AWS_PROXY \
  --integration-http-method POST \
  --uri "arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/arn:aws:lambda:us-east-1:000000000000:function:metrics-query/invocations" \
  --region us-east-1

# Add permissions for API Gateway to invoke Lambda functions
aws --endpoint-url=$LOCALSTACK_ENDPOINT lambda add-permission \
  --function-name csv-reader \
  --statement-id api-gateway-invoke \
  --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:us-east-1:000000000000:$API_ID/*/*" \
  --region us-east-1

aws --endpoint-url=$LOCALSTACK_ENDPOINT lambda add-permission \
  --function-name metrics-query \
  --statement-id api-gateway-invoke \
  --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:us-east-1:000000000000:$API_ID/*/*" \
  --region us-east-1

# Create deployment
aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway create-deployment \
  --rest-api-id $API_ID \
  --stage-name prod \
  --region us-east-1

echo "Setting up API Keys and Usage Plans..."

# Create API Key
API_KEY_ID=$(aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway create-api-key \
  --name csv-reader-api-key \
  --description "API Key for CSV Reader and Metrics API" \
  --enabled \
  --region us-east-1 \
  --query 'id' \
  --output text)

echo "API Key ID: $API_KEY_ID"

# Get the API Key value
API_KEY_VALUE=$(aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway get-api-key \
  --api-key $API_KEY_ID \
  --include-value \
  --region us-east-1 \
  --query 'value' \
  --output text)

echo "API Key Value: $API_KEY_VALUE"

# Create Usage Plan
USAGE_PLAN_ID=$(aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway create-usage-plan \
  --name csv-reader-usage-plan \
  --description "Usage plan for CSV Reader API with rate limiting" \
  --throttle burstLimit=100,rateLimit=50 \
  --quota limit=1000,period=DAY \
  --api-stages apiId=$API_ID,stage=prod \
  --region us-east-1 \
  --query 'id' \
  --output text)

echo "Usage Plan ID: $USAGE_PLAN_ID"

# Associate API Key with Usage Plan
aws --endpoint-url=$LOCALSTACK_ENDPOINT apigateway create-usage-plan-key \
  --usage-plan-id $USAGE_PLAN_ID \
  --key-id $API_KEY_ID \
  --key-type API_KEY \
  --region us-east-1

echo "Deployment completed!"
echo ""
echo "=== API Key Information ==="
echo "API Key ID: $API_KEY_ID"
echo "API Key Value: $API_KEY_VALUE"
echo "Usage Plan: 50 requests/second, 100 burst, 1000 requests/day"
echo ""
echo "=== API Endpoints (with API Key required) ==="
echo "CSV Processing API:"
echo "  Direct Lambda: curl -X POST http://localhost:4566/2015-03-31/functions/csv-reader/invocations -d '{}'"
echo "  API Gateway: curl -X POST http://localhost:4566/restapis/$API_ID/prod/_user_request_/csv -H \"x-api-key: $API_KEY_VALUE\""
echo ""
echo "Metrics Query API:"
echo "  Direct Lambda: curl -X POST http://localhost:4566/2015-03-31/functions/metrics-query/invocations -d '{}'"
echo "  API Gateway: curl -X GET http://localhost:4566/restapis/$API_ID/prod/_user_request_/metrics -H \"x-api-key: $API_KEY_VALUE\""
echo ""
echo "Note: API Gateway requests now require the x-api-key header for authentication."