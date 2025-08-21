#!/bin/bash
set -e

# Get the directory of this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR/.."
TEMPLATE_FILE="$PROJECT_ROOT/template.yaml"

# Set LocalStack AWS credentials and region
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=us-east-1

# Build the SAM application with samlocal
samlocal build --template-file "$TEMPLATE_FILE"

# Wait for LocalStack to be ready
sleep 10

# Deploy to LocalStack using samlocal
echo "Deploying SAM application to LocalStack..."
samlocal deploy --template-file "$TEMPLATE_FILE" --stack-name mapping-app --region us-east-1 --no-confirm-changeset --no-fail-on-empty-changeset --capabilities CAPABILITY_IAM --resolve-s3

echo "Deployment complete. Check LocalStack logs and outputs for details." 