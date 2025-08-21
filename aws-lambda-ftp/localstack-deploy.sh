#!/bin/bash

# LocalStack Deployment Script for AWS Lambda FTP Service
# This script deploys the complete stack to LocalStack for local development

set -e

# Configuration
STACK_NAME="aws-lambda-ftp-local"
TEMPLATE_FILE="template.yml"
REGION="us-east-1"
LOCALSTACK_ENDPOINT="http://localhost:4566"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Starting LocalStack Deployment for AWS Lambda FTP Service${NC}"
echo "================================================================"

# Check if Docker is running
if ! docker info &> /dev/null; then
    echo -e "${RED}❌ Docker is not running. Please start Docker first.${NC}"
    exit 1
fi

# Check if LocalStack is running
if ! curl -s "${LOCALSTACK_ENDPOINT}/health" &> /dev/null; then
    echo -e "${YELLOW}⚠️  LocalStack is not running. Starting it now...${NC}"
    docker-compose up -d localstack
    
    # Wait for LocalStack to be ready
    echo -e "${YELLOW}⏳ Waiting for LocalStack to be ready...${NC}"
    timeout=60
    while [ $timeout -gt 0 ]; do
        if curl -s "${LOCALSTACK_ENDPOINT}/health" &> /dev/null; then
            echo -e "${GREEN}✅ LocalStack is ready!${NC}"
            break
        fi
        sleep 2
        timeout=$((timeout - 2))
    done
    
    if [ $timeout -le 0 ]; then
        echo -e "${RED}❌ LocalStack failed to start within 60 seconds.${NC}"
        exit 1
    fi
fi

# Check if template file exists
if [ ! -f "$TEMPLATE_FILE" ]; then
    echo -e "${RED}❌ Template file $TEMPLATE_FILE not found.${NC}"
    exit 1
fi

echo -e "${YELLOW}📋 LocalStack Deployment Configuration:${NC}"
echo "  Stack Name: $STACK_NAME"
echo "  Template: $TEMPLATE_FILE"
echo "  Region: $REGION"
echo "  LocalStack Endpoint: $LOCALSTACK_ENDPOINT"
echo ""

# Set AWS environment variables for LocalStack
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=$REGION

# Deploy the CloudFormation stack to LocalStack
echo -e "${YELLOW}🔄 Deploying CloudFormation stack to LocalStack...${NC}"
aws cloudformation deploy \
    --template-file "$TEMPLATE_FILE" \
    --stack-name "$STACK_NAME" \
    --capabilities CAPABILITY_IAM \
    --endpoint-url "$LOCALSTACK_ENDPOINT" \
    --parameter-overrides \
        CreateServer=true \
        TransferEndpointType=PUBLIC \
        S3BucketName="$STACK_NAME-files" \
        DynamoDBTableName="$STACK_NAME-files" \
        PresignedUrlExpiration=3600

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ CloudFormation stack deployed successfully to LocalStack!${NC}"
else
    echo -e "${RED}❌ CloudFormation stack deployment failed.${NC}"
    exit 1
fi

# Get stack outputs
echo -e "${YELLOW}📊 Getting stack outputs...${NC}"
aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --endpoint-url "$LOCALSTACK_ENDPOINT" \
    --query 'Stacks[0].Outputs' \
    --output table

# Create test secrets in LocalStack
echo -e "${YELLOW}🔐 Creating test secrets in LocalStack...${NC}"
create_test_secrets

# Test the setup
echo -e "${YELLOW}🧪 Testing the LocalStack setup...${NC}"
test_localstack_setup

echo ""
echo -e "${GREEN}🎉 LocalStack deployment completed successfully!${NC}"
echo ""
echo -e "${YELLOW}📝 LocalStack Information:${NC}"
echo "  Endpoint: $LOCALSTACK_ENDPOINT"
echo "  AWS CLI Configuration:"
echo "    AWS_ACCESS_KEY_ID=test"
echo "    AWS_SECRET_ACCESS_KEY=test"
echo "    AWS_DEFAULT_REGION=$REGION"
echo ""
echo -e "${YELLOW}🔗 Useful LocalStack Commands:${NC}"
echo "  # Start LocalStack"
echo "  docker-compose up -d localstack"
echo ""
echo "  # Stop LocalStack"
echo "  docker-compose down"
echo ""
echo "  # View LocalStack logs"
echo "  docker-compose logs -f localstack"
echo ""
echo "  # Access LocalStack web interface"
echo "  open http://localhost:4566"
echo ""
echo -e "${YELLOW}🧪 Testing Commands:${NC}"
echo "  # Test with LocalStack endpoint"
echo "  ./test-localstack.sh"
echo ""
echo "  # Upload test file"
echo "  aws s3 cp test-example.csv s3://$STACK_NAME-files/ --endpoint-url $LOCALSTACK_ENDPOINT"
echo ""
echo -e "${GREEN}✨ Your LocalStack environment is ready for development!${NC}"


create_test_secrets() {
    # Create test user secret
    local secret_name="aws/transfer/test-server/testuser"
    local secret_json='{
        "Password": "password123",
        "Role": "arn:aws:iam::000000000000:role/TransferUserRole",
        "HomeDirectory": "/home/testuser",
        "AcceptedIpNetwork": "0.0.0.0/0"
    }'
    
    echo "Creating test user secret..."
    aws secretsmanager create-secret \
        --name "$secret_name" \
        --secret-string "$secret_json" \
        --endpoint-url "$LOCALSTACK_ENDPOINT" \
        --region "$REGION" &> /dev/null || true
    
    echo -e "${GREEN}✅ Test secrets created${NC}"
}

test_localstack_setup() {
    # Test S3
    echo "Testing S3..."
    aws s3 ls --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null && echo -e "${GREEN}✅ S3 working${NC}" || echo -e "${RED}❌ S3 failed${NC}"
    
    # Test DynamoDB
    echo "Testing DynamoDB..."
    aws dynamodb list-tables --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null && echo -e "${GREEN}✅ DynamoDB working${NC}" || echo -e "${RED}❌ DynamoDB failed${NC}"
    
    # Test Secrets Manager
    echo "Testing Secrets Manager..."
    aws secretsmanager list-secrets --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null && echo -e "${GREEN}✅ Secrets Manager working${NC}" || echo -e "${RED}❌ Secrets Manager failed${NC}"
    
    # Test Lambda
    echo "Testing Lambda..."
    aws lambda list-functions --endpoint-url "$LOCALSTACK_ENDPOINT" &> /dev/null && echo -e "${GREEN}✅ Lambda working${NC}" || echo -e "${RED}❌ Lambda failed${NC}"
} 