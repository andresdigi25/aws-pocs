#!/bin/bash

# LocalStack endpoint
LOCALSTACK_ENDPOINT="http://localhost:4566"
REGION="us-east-1"

# Set AWS CLI to use LocalStack
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=$REGION

echo "🚀 Deploying AWS resources to LocalStack..."

# Create SNS topic
echo "📢 Creating SNS topic..."
TOPIC_ARN=$(aws sns create-topic \
    --name message-topic \
    --endpoint-url $LOCALSTACK_ENDPOINT \
    --query 'TopicArn' \
    --output text)

echo "✅ SNS topic created: $TOPIC_ARN"

# Package Lambda function
echo "📦 Packaging Lambda function..."
cd lambda
zip -r ../lambda-function.zip . -x "*.pyc" "__pycache__/*"
cd ..

# Create Lambda function
echo "⚡ Creating Lambda function..."
LAMBDA_ARN=$(aws lambda create-function \
    --function-name message-validator \
    --runtime python3.9 \
    --role arn:aws:iam::123456789012:role/lambda-role \
    --handler handler.lambda_handler \
    --zip-file fileb://lambda-function.zip \
    --endpoint-url $LOCALSTACK_ENDPOINT \
    --query 'FunctionArn' \
    --output text)

# Update environment variables separately
aws lambda update-function-configuration \
    --function-name message-validator \
    --environment Variables="{SNS_TOPIC_ARN=$TOPIC_ARN,SNS_ENDPOINT=$LOCALSTACK_ENDPOINT}" \
    --endpoint-url $LOCALSTACK_ENDPOINT

echo "✅ Lambda function created: $LAMBDA_ARN"

# Create API Gateway REST API
echo "🌐 Creating API Gateway..."
API_ID=$(aws apigateway create-rest-api \
    --name message-api \
    --endpoint-url $LOCALSTACK_ENDPOINT \
    --query 'id' \
    --output text)

echo "✅ API Gateway created: $API_ID"

# Get root resource ID
ROOT_RESOURCE_ID=$(aws apigateway get-resources \
    --rest-api-id $API_ID \
    --endpoint-url $LOCALSTACK_ENDPOINT \
    --query 'items[0].id' \
    --output text)

# Create resource for /message
RESOURCE_ID=$(aws apigateway create-resource \
    --rest-api-id $API_ID \
    --parent-id $ROOT_RESOURCE_ID \
    --path-part message \
    --endpoint-url $LOCALSTACK_ENDPOINT \
    --query 'id' \
    --output text)

echo "✅ Resource /message created: $RESOURCE_ID"

# Create POST method
aws apigateway put-method \
    --rest-api-id $API_ID \
    --resource-id $RESOURCE_ID \
    --http-method POST \
    --authorization-type NONE \
    --endpoint-url $LOCALSTACK_ENDPOINT

# Set up Lambda integration
aws apigateway put-integration \
    --rest-api-id $API_ID \
    --resource-id $RESOURCE_ID \
    --http-method POST \
    --type AWS_PROXY \
    --integration-http-method POST \
    --uri "arn:aws:apigateway:$REGION:lambda:path/2015-03-31/functions/$LAMBDA_ARN/invocations" \
    --endpoint-url $LOCALSTACK_ENDPOINT

echo "✅ Lambda integration configured"

# Add CORS support - OPTIONS method
aws apigateway put-method \
    --rest-api-id $API_ID \
    --resource-id $RESOURCE_ID \
    --http-method OPTIONS \
    --authorization-type NONE \
    --endpoint-url $LOCALSTACK_ENDPOINT

aws apigateway put-integration \
    --rest-api-id $API_ID \
    --resource-id $RESOURCE_ID \
    --http-method OPTIONS \
    --type MOCK \
    --request-templates '{"application/json": "{\"statusCode\": 200}"}' \
    --endpoint-url $LOCALSTACK_ENDPOINT

aws apigateway put-integration-response \
    --rest-api-id $API_ID \
    --resource-id $RESOURCE_ID \
    --http-method OPTIONS \
    --status-code 200 \
    --response-parameters '{"method.response.header.Access-Control-Allow-Origin":"'"'"'*'"'"'","method.response.header.Access-Control-Allow-Headers":"'"'"'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token'"'"'","method.response.header.Access-Control-Allow-Methods":"'"'"'GET,POST,OPTIONS'"'"'"}' \
    --endpoint-url $LOCALSTACK_ENDPOINT

aws apigateway put-method-response \
    --rest-api-id $API_ID \
    --resource-id $RESOURCE_ID \
    --http-method OPTIONS \
    --status-code 200 \
    --response-parameters '{"method.response.header.Access-Control-Allow-Origin":false,"method.response.header.Access-Control-Allow-Headers":false,"method.response.header.Access-Control-Allow-Methods":false}' \
    --endpoint-url $LOCALSTACK_ENDPOINT

# Deploy API
aws apigateway create-deployment \
    --rest-api-id $API_ID \
    --stage-name dev \
    --endpoint-url $LOCALSTACK_ENDPOINT

echo "✅ API Gateway deployed"

# Grant Lambda permission to be invoked by API Gateway
aws lambda add-permission \
    --function-name message-validator \
    --statement-id allow-apigateway \
    --action lambda:InvokeFunction \
    --principal apigateway.amazonaws.com \
    --source-arn "arn:aws:execute-api:$REGION:123456789012:$API_ID/*/*" \
    --endpoint-url $LOCALSTACK_ENDPOINT

echo "✅ Lambda permissions configured"

# Clean up zip file
rm -f lambda-function.zip

echo ""
echo "🎉 Deployment completed!"
echo ""
echo "📋 Resource Information:"
echo "   SNS Topic ARN: $TOPIC_ARN"
echo "   Lambda Function ARN: $LAMBDA_ARN"
echo "   API Gateway ID: $API_ID"
echo ""
echo "🔗 API Endpoint:"
echo "   POST $LOCALSTACK_ENDPOINT/restapis/$API_ID/dev/_user_request_/message"
echo ""
echo "💡 Test with:"
echo "   curl -X POST $LOCALSTACK_ENDPOINT/restapis/$API_ID/dev/_user_request_/message \\"
echo "        -H \"Content-Type: application/json\" \\"
echo "        -d '{\"message\": \"Hello World!\"}'"