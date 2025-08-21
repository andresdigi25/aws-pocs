#!/bin/bash

# LocalStack Cleanup Script for AWS Lambda FTP Service
# This script cleans up LocalStack resources

set -e

# Configuration
STACK_NAME="aws-lambda-ftp-local"
LOCALSTACK_ENDPOINT="http://localhost:4566"
REGION="us-east-1"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${GREEN}🧹 LocalStack Cleanup for AWS Lambda FTP Service${NC}"
echo "====================================================="

# Set AWS environment variables for LocalStack
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=$REGION

# Check if LocalStack is running
if ! curl -s "${LOCALSTACK_ENDPOINT}/health" &> /dev/null; then
    echo -e "${YELLOW}⚠️  LocalStack is not running. Nothing to clean up.${NC}"
    exit 0
fi

echo -e "${GREEN}✅ LocalStack is running${NC}"
echo ""

# Function to delete CloudFormation stack
delete_stack() {
    echo -e "${YELLOW}🗑️  Deleting CloudFormation stack: $STACK_NAME${NC}"
    
    if aws cloudformation describe-stacks --stack-name "$STACK_NAME" --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null; then
        aws cloudformation delete-stack --stack-name "$STACK_NAME" --endpoint-url "$LOCALSTACK_ENDPOINT"
        echo -e "${GREEN}✅ Stack deletion initiated${NC}"
        
        # Wait for stack deletion to complete
        echo -e "${YELLOW}⏳ Waiting for stack deletion to complete...${NC}"
        aws cloudformation wait stack-delete-complete --stack-name "$STACK_NAME" --endpoint-url "$LOCALSTACK_ENDPOINT"
        echo -e "${GREEN}✅ Stack deleted successfully${NC}"
    else
        echo -e "${YELLOW}⚠️  Stack $STACK_NAME not found${NC}"
    fi
}

# Function to clean up S3 buckets
cleanup_s3() {
    echo -e "${YELLOW}🗑️  Cleaning up S3 buckets...${NC}"
    
    # List and delete buckets that match our pattern
    buckets=$(aws s3 ls --endpoint-url "$LOCALSTACK_ENDPOINT" | grep "$STACK_NAME" | awk '{print $3}')
    
    for bucket in $buckets; do
        echo "  Deleting bucket: $bucket"
        aws s3 rb "s3://$bucket" --force --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null || true
    done
    
    echo -e "${GREEN}✅ S3 cleanup completed${NC}"
}

# Function to clean up DynamoDB tables
cleanup_dynamodb() {
    echo -e "${YELLOW}🗑️  Cleaning up DynamoDB tables...${NC}"
    
    # List and delete tables that match our pattern
    tables=$(aws dynamodb list-tables --endpoint-url "$LOCALSTACK_ENDPOINT" --query 'TableNames[?contains(@, `aws-lambda-ftp-local`)]' --output text)
    
    for table in $tables; do
        if [ -n "$table" ] && [ "$table" != "None" ]; then
            echo "  Deleting table: $table"
            aws dynamodb delete-table --table-name "$table" --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null || true
        fi
    done
    
    echo -e "${GREEN}✅ DynamoDB cleanup completed${NC}"
}

# Function to clean up Lambda functions
cleanup_lambda() {
    echo -e "${YELLOW}🗑️  Cleaning up Lambda functions...${NC}"
    
    # List and delete functions that match our pattern
    functions=$(aws lambda list-functions --endpoint-url "$LOCALSTACK_ENDPOINT" --query 'Functions[?contains(FunctionName, `aws-lambda-ftp-local`)].FunctionName' --output text)
    
    for func in $functions; do
        if [ -n "$func" ] && [ "$func" != "None" ]; then
            echo "  Deleting function: $func"
            aws lambda delete-function --function-name "$func" --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null || true
        fi
    done
    
    echo -e "${GREEN}✅ Lambda cleanup completed${NC}"
}

# Function to clean up API Gateway
cleanup_apigateway() {
    echo -e "${YELLOW}🗑️  Cleaning up API Gateway...${NC}"
    
    # List and delete APIs that match our pattern
    apis=$(aws apigateway get-rest-apis --endpoint-url "$LOCALSTACK_ENDPOINT" --query 'items[?contains(name, `File Retrieval API`)].id' --output text)
    
    for api_id in $apis; do
        if [ -n "$api_id" ] && [ "$api_id" != "None" ]; then
            echo "  Deleting API: $api_id"
            aws apigateway delete-rest-api --rest-api-id "$api_id" --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null || true
        fi
    done
    
    echo -e "${GREEN}✅ API Gateway cleanup completed${NC}"
}

# Function to clean up Secrets Manager
cleanup_secrets() {
    echo -e "${YELLOW}🗑️  Cleaning up Secrets Manager...${NC}"
    
    # List and delete secrets that match our pattern
    secrets=$(aws secretsmanager list-secrets --endpoint-url "$LOCALSTACK_ENDPOINT" --query 'SecretList[?contains(Name, `aws/transfer`)].Name' --output text)
    
    for secret in $secrets; do
        if [ -n "$secret" ] && [ "$secret" != "None" ]; then
            echo "  Deleting secret: $secret"
            aws secretsmanager delete-secret --secret-id "$secret" --force-delete-without-recovery --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null || true
        fi
    done
    
    echo -e "${GREEN}✅ Secrets Manager cleanup completed${NC}"
}

# Function to clean up CloudWatch logs
cleanup_cloudwatch() {
    echo -e "${YELLOW}🗑️  Cleaning up CloudWatch logs...${NC}"
    
    # List and delete log groups that match our pattern
    log_groups=$(aws logs describe-log-groups --endpoint-url "$LOCALSTACK_ENDPOINT" --query 'logGroups[?contains(logGroupName, `aws-lambda-ftp-local`)].logGroupName' --output text)
    
    for log_group in $log_groups; do
        if [ -n "$log_group" ] && [ "$log_group" != "None" ]; then
            echo "  Deleting log group: $log_group"
            aws logs delete-log-group --log-group-name "$log_group" --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null || true
        fi
    done
    
    echo -e "${GREEN}✅ CloudWatch cleanup completed${NC}"
}

# Function to stop LocalStack
stop_localstack() {
    echo -e "${YELLOW}🛑 Stopping LocalStack...${NC}"
    docker-compose down
    echo -e "${GREEN}✅ LocalStack stopped${NC}"
}

# Main cleanup process
echo -e "${BLUE}Starting cleanup process...${NC}"
echo ""

# Delete CloudFormation stack (this should clean up most resources)
delete_stack

# Clean up any remaining resources
cleanup_s3
cleanup_dynamodb
cleanup_lambda
cleanup_apigateway
cleanup_secrets
cleanup_cloudwatch

# Optionally stop LocalStack
echo ""
read -p "Do you want to stop LocalStack as well? (y/N): " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    stop_localstack
fi

echo ""
echo -e "${GREEN}🎉 LocalStack cleanup completed successfully!${NC}"
echo ""
echo -e "${YELLOW}📝 What was cleaned up:${NC}"
echo "  ✅ CloudFormation stack: $STACK_NAME"
echo "  ✅ S3 buckets with pattern: $STACK_NAME*"
echo "  ✅ DynamoDB tables with pattern: $STACK_NAME*"
echo "  ✅ Lambda functions with pattern: aws-lambda-ftp-local*"
echo "  ✅ API Gateway APIs with 'File Retrieval API' in name"
echo "  ✅ Secrets Manager secrets with 'aws/transfer' pattern"
echo "  ✅ CloudWatch log groups with pattern: aws-lambda-ftp-local*"
echo ""
echo -e "${GREEN}✨ Your LocalStack environment is now clean!${NC}" 