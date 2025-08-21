#!/bin/bash
set -e

QUEUE_URL="http://localhost:4566/000000000000/mapping-queue"

# Send a test message to SQS
echo "Sending test message to SQS..."
aws --endpoint-url=http://localhost:4566 sqs send-message --queue-url $QUEUE_URL --message-body '{"action": "get_mapping"}'

echo "Check CloudWatch logs for Lambda invocation." 