#!/bin/bash

# LocalStack endpoint
LOCALSTACK_ENDPOINT="http://localhost:4566"
REGION="us-east-1"

# Set AWS CLI to use LocalStack
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=$REGION

echo "🧹 Cleaning up AWS resources from LocalStack..."

# Get API ID if it exists
API_ID=$(aws apigateway get-rest-apis \
    --endpoint-url $LOCALSTACK_ENDPOINT \
    --query 'items[?name==`message-api`].id' \
    --output text 2>/dev/null)

if [ ! -z "$API_ID" ] && [ "$API_ID" != "None" ]; then
    echo "🌐 Deleting API Gateway: $API_ID"
    aws apigateway delete-rest-api \
        --rest-api-id $API_ID \
        --endpoint-url $LOCALSTACK_ENDPOINT
    echo "✅ API Gateway deleted"
else
    echo "ℹ️  No API Gateway found"
fi

# Delete Lambda function
if aws lambda get-function --function-name message-validator --endpoint-url $LOCALSTACK_ENDPOINT >/dev/null 2>&1; then
    echo "⚡ Deleting Lambda function: message-validator"
    aws lambda delete-function \
        --function-name message-validator \
        --endpoint-url $LOCALSTACK_ENDPOINT
    echo "✅ Lambda function deleted"
else
    echo "ℹ️  No Lambda function found"
fi

# Delete SNS topic
TOPIC_ARN=$(aws sns list-topics \
    --endpoint-url $LOCALSTACK_ENDPOINT \
    --query 'Topics[?contains(TopicArn, `message-topic`)].TopicArn' \
    --output text 2>/dev/null)

if [ ! -z "$TOPIC_ARN" ] && [ "$TOPIC_ARN" != "None" ]; then
    echo "📢 Deleting SNS topic: $TOPIC_ARN"
    aws sns delete-topic \
        --topic-arn $TOPIC_ARN \
        --endpoint-url $LOCALSTACK_ENDPOINT
    echo "✅ SNS topic deleted"
else
    echo "ℹ️  No SNS topic found"
fi

# Delete CloudWatch log group
if aws logs describe-log-groups --log-group-name-prefix "/aws/lambda/message-validator" --endpoint-url $LOCALSTACK_ENDPOINT --query 'logGroups' --output text | grep -q "/aws/lambda/message-validator"; then
    echo "📋 Deleting CloudWatch log group"
    aws logs delete-log-group \
        --log-group-name "/aws/lambda/message-validator" \
        --endpoint-url $LOCALSTACK_ENDPOINT
    echo "✅ CloudWatch log group deleted"
else
    echo "ℹ️  No CloudWatch log group found"
fi

# Clean up local files
echo "🗂️  Cleaning up local build files"
rm -f lambda-function*.zip

echo ""
echo "🎉 Cleanup completed!"
echo ""
echo "💡 To stop LocalStack completely, run:"
echo "   docker-compose down -v"