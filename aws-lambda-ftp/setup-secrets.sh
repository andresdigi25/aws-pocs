#!/bin/bash

# AWS Secrets Manager Setup Script for AWS Lambda FTP Service
# This script helps create secrets for user authentication

set -e

# Configuration
REGION="us-east-1"  # Change this to your preferred region
SERVER_ID="your-server-id"  # Replace with your actual server ID

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${GREEN}🔐 AWS Secrets Manager Setup for Lambda FTP Service${NC}"
echo "========================================================"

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

# Function to create a user secret
create_user_secret() {
    local username=$1
    local password=$2
    local role_arn=$3
    local home_directory=$4
    
    local secret_name="aws/transfer/${SERVER_ID}/${username}"
    
    # Create the secret JSON
    local secret_json=$(cat <<EOF
{
    "Password": "${password}",
    "Role": "${role_arn}",
    "HomeDirectory": "${home_directory}",
    "AcceptedIpNetwork": "0.0.0.0/0"
}
EOF
)
    
    echo -e "${YELLOW}Creating secret for user: ${username}${NC}"
    echo "Secret name: ${secret_name}"
    
    # Check if secret already exists
    if aws secretsmanager describe-secret --secret-id "${secret_name}" --region "${REGION}" &> /dev/null; then
        echo -e "${YELLOW}Secret already exists. Updating...${NC}"
        aws secretsmanager update-secret \
            --secret-id "${secret_name}" \
            --secret-string "${secret_json}" \
            --region "${REGION}"
    else
        echo -e "${BLUE}Creating new secret...${NC}"
        aws secretsmanager create-secret \
            --name "${secret_name}" \
            --secret-string "${secret_json}" \
            --region "${REGION}"
    fi
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ Secret created/updated successfully for user: ${username}${NC}"
    else
        echo -e "${RED}❌ Failed to create/update secret for user: ${username}${NC}"
        return 1
    fi
}

# Function to create SSH user secret
create_ssh_user_secret() {
    local username=$1
    local public_key=$2
    local role_arn=$3
    local home_directory=$4
    
    local secret_name="aws/transfer/${SERVER_ID}/${username}"
    
    # Create the secret JSON
    local secret_json=$(cat <<EOF
{
    "PublicKey": "${public_key}",
    "Role": "${role_arn}",
    "HomeDirectory": "${home_directory}",
    "AcceptedIpNetwork": "0.0.0.0/0"
}
EOF
)
    
    echo -e "${YELLOW}Creating SSH secret for user: ${username}${NC}"
    echo "Secret name: ${secret_name}"
    
    # Check if secret already exists
    if aws secretsmanager describe-secret --secret-id "${secret_name}" --region "${REGION}" &> /dev/null; then
        echo -e "${YELLOW}Secret already exists. Updating...${NC}"
        aws secretsmanager update-secret \
            --secret-id "${secret_name}" \
            --secret-string "${secret_json}" \
            --region "${REGION}"
    else
        echo -e "${BLUE}Creating new secret...${NC}"
        aws secretsmanager create-secret \
            --name "${secret_name}" \
            --secret-string "${secret_json}" \
            --region "${REGION}"
    fi
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ SSH secret created/updated successfully for user: ${username}${NC}"
    else
        echo -e "${RED}❌ Failed to create/update SSH secret for user: ${username}${NC}"
        return 1
    fi
}

# Main menu
show_menu() {
    echo ""
    echo -e "${BLUE}Choose an option:${NC}"
    echo "1. Create password-based user"
    echo "2. Create SSH key-based user"
    echo "3. List existing secrets"
    echo "4. Delete a secret"
    echo "5. Exit"
    echo ""
    read -p "Enter your choice (1-5): " choice
}

# Interactive mode
interactive_mode() {
    echo -e "${YELLOW}Interactive mode - Let's set up your users${NC}"
    echo ""
    
    while true; do
        show_menu
        
        case $choice in
            1)
                echo ""
                read -p "Enter username: " username
                read -s -p "Enter password: " password
                echo ""
                read -p "Enter IAM role ARN (or press Enter for default): " role_arn
                read -p "Enter home directory (or press Enter for default): " home_directory
                
                # Set defaults if not provided
                role_arn=${role_arn:-"arn:aws:iam::ACCOUNT:role/TransferUserRole"}
                home_directory=${home_directory:-"/home/${username}"}
                
                create_user_secret "$username" "$password" "$role_arn" "$home_directory"
                ;;
            2)
                echo ""
                read -p "Enter username: " username
                echo "Enter public key (paste the entire key and press Enter):"
                read -r public_key
                read -p "Enter IAM role ARN (or press Enter for default): " role_arn
                read -p "Enter home directory (or press Enter for default): " home_directory
                
                # Set defaults if not provided
                role_arn=${role_arn:-"arn:aws:iam::ACCOUNT:role/TransferUserRole"}
                home_directory=${home_directory:-"/home/${username}"}
                
                create_ssh_user_secret "$username" "$public_key" "$role_arn" "$home_directory"
                ;;
            3)
                echo ""
                echo -e "${YELLOW}Listing secrets for server: ${SERVER_ID}${NC}"
                aws secretsmanager list-secrets \
                    --region "${REGION}" \
                    --filters Key=name,Values="aws/transfer/${SERVER_ID}/" \
                    --query 'SecretList[*].{Name:Name,LastModifiedDate:LastModifiedDate}' \
                    --output table
                ;;
            4)
                echo ""
                read -p "Enter username to delete: " username
                local secret_name="aws/transfer/${SERVER_ID}/${username}"
                echo -e "${YELLOW}Deleting secret: ${secret_name}${NC}"
                aws secretsmanager delete-secret \
                    --secret-id "${secret_name}" \
                    --force-delete-without-recovery \
                    --region "${REGION}"
                echo -e "${GREEN}✅ Secret deleted successfully${NC}"
                ;;
            5)
                echo -e "${GREEN}Goodbye!${NC}"
                exit 0
                ;;
            *)
                echo -e "${RED}Invalid choice. Please try again.${NC}"
                ;;
        esac
    done
}

# Quick setup mode
quick_setup() {
    echo -e "${YELLOW}Quick setup mode - Creating example users${NC}"
    echo ""
    
    # Create example users
    create_user_secret "testuser" "password123" "arn:aws:iam::ACCOUNT:role/TransferUserRole" "/home/testuser"
    create_user_secret "admin" "admin123" "arn:aws:iam::ACCOUNT:role/TransferAdminRole" "/home/admin"
    
    echo ""
    echo -e "${GREEN}✅ Quick setup completed!${NC}"
    echo ""
    echo -e "${YELLOW}📝 Next steps:${NC}"
    echo "1. Update the IAM role ARNs with your actual account ID"
    echo "2. Change the passwords to secure values"
    echo "3. Configure IP restrictions if needed"
    echo "4. Test the SFTP connection"
}

# Check command line arguments
if [ "$1" = "--quick" ]; then
    quick_setup
elif [ "$1" = "--interactive" ]; then
    interactive_mode
else
    echo -e "${YELLOW}Usage:${NC}"
    echo "  $0 --interactive    # Interactive mode"
    echo "  $0 --quick          # Quick setup with example users"
    echo ""
    echo -e "${YELLOW}Before running, please update the SERVER_ID variable in this script.${NC}"
    echo ""
    interactive_mode
fi 