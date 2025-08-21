#!/bin/bash

# AWS Lambda FTP Service Deployment Script
# This script deploys the complete AWS Lambda FTP service stack

set -e

# Configuration
STACK_NAME="aws-lambda-ftp"
TEMPLATE_FILE="template.yml"
REGION="us-east-1"  # Change this to your preferred region

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Starting AWS Lambda FTP Service Deployment${NC}"
echo "=================================================="

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo -e "${RED}❌ AWS CLI is not installed. Please install it first.${NC}"
    exit 1
fi

# Check if AWS credentials are configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}❌ AWS credentials are not configured. Please run 'aws configure' first.${NC}"
    exit 1
fi

# Check if template file exists
if [ ! -f "$TEMPLATE_FILE" ]; then
    echo -e "${RED}❌ Template file $TEMPLATE_FILE not found.${NC}"
    exit 1
fi

echo -e "${YELLOW}📋 Deployment Configuration:${NC}"
echo "  Stack Name: $STACK_NAME"
echo "  Template: $TEMPLATE_FILE"
echo "  Region: $REGION"
echo ""

# Deploy the CloudFormation stack
echo -e "${YELLOW}🔄 Deploying CloudFormation stack...${NC}"
aws cloudformation deploy \
    --template-file "$TEMPLATE_FILE" \
    --stack-name "$STACK_NAME" \
    --capabilities CAPABILITY_IAM \
    --region "$REGION" \
    --parameter-overrides \
        CreateServer=true \
        TransferEndpointType=PUBLIC \
        S3BucketName="$STACK_NAME-files" \
        DynamoDBTableName="$STACK_NAME-files" \
        PresignedUrlExpiration=3600

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ CloudFormation stack deployed successfully!${NC}"
else
    echo -e "${RED}❌ CloudFormation stack deployment failed.${NC}"
    exit 1
fi

# Get stack outputs
echo -e "${YELLOW}📊 Getting stack outputs...${NC}"
aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --region "$REGION" \
    --query 'Stacks[0].Outputs' \
    --output table

echo ""
echo -e "${GREEN}🎉 Deployment completed successfully!${NC}"
echo ""
echo -e "${YELLOW}📝 Next steps:${NC}"
echo "1. Configure AWS Secrets Manager with user credentials:"
echo "   aws secretsmanager create-secret --name 'aws/transfer/{serverId}/{username}' --secret-string '{\"Password\":\"your-password\",\"Role\":\"arn:aws:iam::ACCOUNT:role/TransferUserRole\"}'"
echo ""
echo "2. Get your API key from the AWS Console:"
echo "   - Go to API Gateway > API Keys"
echo "   - Find the key with name 'FileRetrievalApiKey'"
echo ""
echo "3. Test file upload via SFTP:"
echo "   - Use the Transfer Server endpoint from the stack outputs"
echo "   - Connect with your configured credentials"
echo ""
echo "4. Test file retrieval API:"
echo "   - Use the API URL from stack outputs"
echo "   - Include your API key in the x-api-key header"
echo ""
echo -e "${YELLOW}🔗 Useful commands:${NC}"
echo "  # Get stack outputs"
echo "  aws cloudformation describe-stacks --stack-name $STACK_NAME --query 'Stacks[0].Outputs' --output table"
echo ""
echo "  # Delete stack (if needed)"
echo "  aws cloudformation delete-stack --stack-name $STACK_NAME"
echo ""
echo -e "${GREEN}✨ Your AWS Lambda FTP service is ready to use!${NC}" 