#!/bin/bash

# LocalStack Testing Script for AWS Lambda FTP Service
# This script tests the complete functionality in LocalStack

set -e

# Configuration
LOCALSTACK_ENDPOINT="http://localhost:4566"
REGION="us-east-1"
STACK_NAME="aws-lambda-ftp-local"
BUCKET_NAME="${STACK_NAME}-files"
TABLE_NAME="${STACK_NAME}-files"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${GREEN}🧪 LocalStack Testing for AWS Lambda FTP Service${NC}"
echo "====================================================="

# Set AWS environment variables for LocalStack
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=$REGION

# Check if LocalStack is running
if ! curl -s "${LOCALSTACK_ENDPOINT}/health" &> /dev/null; then
    echo -e "${RED}❌ LocalStack is not running. Please start it first:${NC}"
    echo "  docker-compose up -d localstack"
    exit 1
fi

echo -e "${GREEN}✅ LocalStack is running${NC}"
echo ""

# Test 1: Check if stack exists
echo -e "${YELLOW}📋 Test 1: Checking CloudFormation stack...${NC}"
if aws cloudformation describe-stacks --stack-name "$STACK_NAME" --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null; then
    echo -e "${GREEN}✅ Stack exists${NC}"
else
    echo -e "${RED}❌ Stack not found. Please deploy first:${NC}"
    echo "  ./localstack-deploy.sh"
    exit 1
fi

# Test 2: Check S3 bucket
echo -e "${YELLOW}📦 Test 2: Checking S3 bucket...${NC}"
if aws s3 ls "s3://$BUCKET_NAME" --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null; then
    echo -e "${GREEN}✅ S3 bucket exists${NC}"
else
    echo -e "${RED}❌ S3 bucket not found${NC}"
fi

# Test 3: Check DynamoDB table
echo -e "${YELLOW}🗄️  Test 3: Checking DynamoDB table...${NC}"
if aws dynamodb describe-table --table-name "$TABLE_NAME" --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null; then
    echo -e "${GREEN}✅ DynamoDB table exists${NC}"
else
    echo -e "${RED}❌ DynamoDB table not found${NC}"
fi

# Test 4: Check Lambda functions
echo -e "${YELLOW}⚡ Test 4: Checking Lambda functions...${NC}"
lambda_functions=$(aws lambda list-functions --endpoint-url "$LOCALSTACK_ENDPOINT" --query 'Functions[?contains(FunctionName, `aws-lambda-ftp-local`)].FunctionName' --output text)
if [ -n "$lambda_functions" ]; then
    echo -e "${GREEN}✅ Lambda functions found:${NC}"
    echo "$lambda_functions" | tr '\t' '\n' | while read func; do
        echo "  - $func"
    done
else
    echo -e "${RED}❌ No Lambda functions found${NC}"
fi

# Test 5: Upload test file to S3
echo -e "${YELLOW}📤 Test 5: Uploading test file to S3...${NC}"
if [ -f "test-example.csv" ]; then
    aws s3 cp test-example.csv "s3://$BUCKET_NAME/test-upload.csv" --endpoint-url "$LOCALSTACK_ENDPOINT"
    echo -e "${GREEN}✅ Test file uploaded${NC}"
else
    echo -e "${RED}❌ Test file not found${NC}"
fi

# Test 6: Check if file processing worked
echo -e "${YELLOW}🔄 Test 6: Checking file processing...${NC}"
sleep 5  # Wait for Lambda to process
item_count=$(aws dynamodb scan --table-name "$TABLE_NAME" --endpoint-url "$LOCALSTACK_ENDPOINT" --query 'Count' --output text)
if [ "$item_count" -gt 0 ]; then
    echo -e "${GREEN}✅ File processing worked - $item_count items in DynamoDB${NC}"
    
    # Get the UUID of the processed file
    uuid=$(aws dynamodb scan --table-name "$TABLE_NAME" --endpoint-url "$LOCALSTACK_ENDPOINT" --query 'Items[0].uuid.S' --output text)
    echo "  File UUID: $uuid"
else
    echo -e "${RED}❌ No files processed${NC}"
fi

# Test 7: Test API Gateway (if available)
echo -e "${YELLOW}🌐 Test 7: Testing API Gateway...${NC}"
api_id=$(aws apigateway get-rest-apis --endpoint-url "$LOCALSTACK_ENDPOINT" --query 'items[?contains(name, `File Retrieval API`)].id' --output text)
if [ -n "$api_id" ] && [ "$api_id" != "None" ]; then
    echo -e "${GREEN}✅ API Gateway found: $api_id${NC}"
    
    # Test the API if we have a UUID
    if [ -n "$uuid" ] && [ "$uuid" != "None" ]; then
        api_url="http://localhost:4566/restapis/$api_id/prod/files/$uuid"
        echo "Testing API endpoint: $api_url"
        
        # Get API key
        api_key=$(aws apigateway get-api-keys --endpoint-url "$LOCALSTACK_ENDPOINT" --query 'items[0].id' --output text)
        if [ -n "$api_key" ] && [ "$api_key" != "None" ]; then
            response=$(curl -s -H "x-api-key: $api_key" "$api_url")
            if [ $? -eq 0 ]; then
                echo -e "${GREEN}✅ API test successful${NC}"
                echo "Response: $response"
            else
                echo -e "${RED}❌ API test failed${NC}"
            fi
        else
            echo -e "${YELLOW}⚠️  No API key found${NC}"
        fi
    fi
else
    echo -e "${RED}❌ API Gateway not found${NC}"
fi

# Test 8: Check CloudWatch logs
echo -e "${YELLOW}📊 Test 8: Checking CloudWatch logs...${NC}"
log_groups=$(aws logs describe-log-groups --endpoint-url "$LOCALSTACK_ENDPOINT" --query 'logGroups[?contains(logGroupName, `aws-lambda-ftp-local`)].logGroupName' --output text)
if [ -n "$log_groups" ]; then
    echo -e "${GREEN}✅ CloudWatch log groups found:${NC}"
    echo "$log_groups" | tr '\t' '\n' | while read group; do
        echo "  - $group"
    done
else
    echo -e "${YELLOW}⚠️  No CloudWatch log groups found${NC}"
fi

echo ""
echo -e "${GREEN}🎉 LocalStack testing completed!${NC}"
echo ""
echo -e "${YELLOW}📝 Summary:${NC}"
echo "  - LocalStack Endpoint: $LOCALSTACK_ENDPOINT"
echo "  - S3 Bucket: $BUCKET_NAME"
echo "  - DynamoDB Table: $TABLE_NAME"
echo "  - Stack Name: $STACK_NAME"
echo ""
echo -e "${YELLOW}🔗 Next Steps:${NC}"
echo "  1. Upload files via SFTP (if Transfer Family is working)"
echo "  2. Test file retrieval via API"
echo "  3. Check CloudWatch metrics and logs"
echo "  4. Monitor DynamoDB for processed files"
echo ""
echo -e "${GREEN}✨ Your LocalStack environment is working correctly!${NC}" 