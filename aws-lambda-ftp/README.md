# AWS Lambda FTP Service

A comprehensive AWS-based file transfer and processing service that integrates AWS Transfer Family, API Gateway, Lambda, CloudWatch, DynamoDB, and S3. **Now with LocalStack support for local development!**

## Architecture Overview

This service provides:
- **SFTP/FTP Server**: AWS Transfer Family endpoint for file uploads
- **File Processing**: Automatic CSV file processing and metadata extraction
- **Data Storage**: DynamoDB for file metadata and S3 for file storage
- **API Access**: REST API with API key authentication for file retrieval
- **Monitoring**: CloudWatch metrics and logs for observability
- **Local Development**: Full LocalStack support for local testing

## 🔐 Authentication & Authorization Integration

This service implements a sophisticated **custom identity provider** for AWS Transfer Family using API Gateway and Lambda, with user credentials stored in Secrets Manager. This provides centralized, secure, and flexible user management.

### Integration Architecture

The authentication system integrates four key AWS services:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Transfer      │    │   API Gateway   │    │     Lambda      │    │   Secrets       │
│   Family        │───▶│   (Custom       │───▶│   (Identity     │───▶│   Manager       │
│   Server        │    │   Identity      │    │   Provider)     │    │   (User         │
│                 │    │   Provider)     │    │                 │    │   Credentials)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘    └─────────────────┘
```

### 1. **AWS Transfer Family Server** 🏠

#### What it does:
- Provides SFTP/FTP endpoints for file uploads
- Handles file transfer protocols (SFTP, FTP, FTPS)
- Manages user sessions and connections
- Uses custom identity provider for authentication

#### Configuration:
```yaml
TransferServer:
  Type: AWS::Transfer::Server
  Properties:
    IdentityProviderType: API_GATEWAY  # Uses custom identity provider
    IdentityProviderDetails:
      InvocationRole: !GetAtt TransferIdentityProviderRole.Arn
      Url: https://api-gateway-url/prod/servers/{serverId}/users/{username}/config
```

### 2. **API Gateway** 🌐

#### What it does:
- Acts as the **custom identity provider** for Transfer Family
- Routes authentication requests to Lambda
- Handles the authentication API endpoints
- Provides IAM-based security

#### API Structure:
```
/servers/{serverId}/users/{username}/config
```

#### Key Components:

**API Gateway Resources**:
```yaml
ServersResource: /servers
ServerIdResource: /servers/{serverId}
UsersResource: /servers/{serverId}/users
UserNameResource: /servers/{serverId}/users/{username}
GetUserConfigResource: /servers/{serverId}/users/{username}/config
```

**API Gateway Method**:
```yaml
GetUserConfigRequest:
  Type: AWS::ApiGateway::Method
  Properties:
    AuthorizationType: AWS_IAM  # Transfer Family authenticates with IAM
    HttpMethod: GET
    Integration:
      Type: AWS
      IntegrationHttpMethod: POST
      Uri: arn:aws:apigateway:region:lambda:path/functions/{lambda-arn}/invocations
```

### 3. **Lambda Function (Identity Provider)** ⚡

#### What it does:
- **Authenticates users** against Secrets Manager
- **Validates credentials** (password or SSH keys)
- **Returns user configuration** for Transfer Family
- **Handles IP restrictions** and protocol-specific settings

#### Authentication Flow:

```python
def lambda_handler(event, context):
    # 1. Extract parameters from Transfer Family
    input_serverId = event["serverId"]
    input_username = event["username"]
    input_protocol = event["protocol"]  # SFTP, FTP, FTPS
    input_sourceIp = event["sourceIp"]
    input_password = event.get("password", "")
    
    # 2. Determine authentication type
    if input_password != "":
        authentication_type = "PASSWORD"
    else:
        authentication_type = "SSH"  # For SFTP with SSH keys
    
    # 3. Retrieve user config from Secrets Manager
    secret = get_secret(f"aws/transfer/{input_serverId}/{input_username}")
    
    # 4. Authenticate user
    user_authenticated = authenticate_user(authentication_type, secret_dict, input_password, input_protocol)
    ip_match = check_ipaddress(secret_dict, input_sourceIp, input_protocol)
    
    # 5. Return user configuration or empty response (denial)
    if user_authenticated and ip_match:
        return build_response(secret_dict, authentication_type, input_protocol)
    else:
        return {}  # Access denied
```

### 4. **Secrets Manager** 🔒

#### What it does:
- **Stores user credentials** and configuration
- **Provides secure access** to user data
- **Supports protocol-specific settings**
- **Encrypts sensitive information**

#### Secret Structure:
```json
{
  "Password": "user_password",
  "Role": "arn:aws:iam::ACCOUNT:role/TransferUserRole",
  "HomeDirectory": "/home/username",
  "AcceptedIpNetwork": "192.168.1.0/24",
  "PublicKey": "ssh-rsa AAAAB3NzaC1yc2E...",
  "SFTPPassword": "sftp_specific_password",
  "FTPPassword": "ftp_specific_password"
}
```

#### Secret Naming Convention:
```
aws/transfer/{serverId}/{username}
```

## 🔄 Complete Authentication Flow

### Step 1: User Connection
```
User connects to SFTP server
↓
Transfer Family receives connection
↓
Transfer Family needs to authenticate user
```

### Step 2: API Gateway Call
```
Transfer Family calls API Gateway
GET /servers/{serverId}/users/{username}/config
↓
API Gateway authenticates with IAM role
↓
API Gateway invokes Lambda function
```

### Step 3: Lambda Authentication
```
Lambda receives authentication request
↓
Lambda retrieves user secret from Secrets Manager
↓
Lambda validates credentials:
  - Password authentication (FTP/SFTP)
  - SSH key authentication (SFTP)
  - IP address restrictions
↓
Lambda returns user configuration or empty response
```

### Step 4: Transfer Family Response
```
Transfer Family receives response from Lambda
↓
If configuration returned:
  - User authenticated successfully
  - User gets access to specified home directory
  - User can upload/download files
↓
If empty response:
  - Access denied
  - Connection terminated
```

## 🔧 Key Integration Points

### 1. **IAM Roles and Permissions**

#### **Transfer Identity Provider Role**:
```yaml
TransferIdentityProviderRole:
  Type: AWS::IAM::Role
  Properties:
    AssumeRolePolicyDocument:
      Statement:
        - Effect: Allow
          Principal:
            Service: transfer.amazonaws.com
          Action: sts:AssumeRole
    Policies:
      - PolicyName: TransferCanInvokeThisApi
        PolicyDocument:
          Statement:
            - Effect: Allow
              Action: execute-api:Invoke
              Resource: arn:aws:execute-api:region:account:api-id/prod/GET/*
```

#### **Lambda Execution Role**:
```yaml
LambdaExecutionRole:
  Type: AWS::IAM::Role
  Properties:
    Policies:
      - PolicyName: LambdaSecretsPolicy
        PolicyDocument:
          Statement:
            - Effect: Allow
              Action: secretsmanager:GetSecretValue
              Resource: arn:aws:secretsmanager:region:account:secret:aws/transfer/*
```

### 2. **API Gateway Integration**

#### **Request Template**:
```json
{
  "username": "$util.urlDecode($input.params('username'))",
  "password": "$util.escapeJavaScript($input.params('Password')).replaceAll(\"\\'\",\"'\")",
  "protocol": "$input.params('protocol')",
  "serverId": "$input.params('serverId')",
  "sourceIp": "$input.params('sourceIp')"
}
```

#### **Response Model**:
```json
{
  "HomeDirectory": "string",
  "Role": "string",
  "Policy": "string",
  "PublicKeys": ["string"]
}
```

### 3. **Secrets Manager Integration**

#### **Secret Retrieval**:
```python
def get_secret(secret_id):
    client = boto3.session.Session().client(
        service_name="secretsmanager", 
        region_name=region
    )
    
    response = client.get_secret_value(SecretId=secret_id)
    return response["SecretString"]
```

## 🎯 Benefits of This Integration

### 1. **Centralized User Management**
- All user credentials in one place (Secrets Manager)
- Easy to add/remove users without server restarts
- Protocol-specific configurations
- No need to manage user accounts on individual servers

### 2. **Flexible Authentication**
- Password-based authentication (FTP/SFTP)
- SSH key authentication (SFTP)
- IP-based access control
- Protocol-specific settings
- Support for multiple authentication methods per user

### 3. **Security**
- Credentials encrypted in Secrets Manager
- IAM-based access control
- Audit trails through CloudWatch logs
- No hardcoded credentials
- Automatic credential rotation support

### 4. **Scalability**
- Stateless Lambda functions
- API Gateway handles high concurrency
- Easy to add more authentication logic
- Horizontal scaling capabilities

### 5. **Operational Excellence**
- Centralized logging and monitoring
- Easy troubleshooting
- Automated deployment
- Version control for configurations

## 🔍 Example User Scenarios

### Scenario 1: Password Authentication
```
1. User connects: sftp://username@server.com
2. Transfer Family calls API: GET /servers/server1/users/username/config
3. Lambda checks: Password matches stored secret
4. Lambda returns: { "Role": "arn:aws:iam::...", "HomeDirectory": "/home/username" }
5. User authenticated and connected
```

### Scenario 2: SSH Key Authentication
```
1. User connects: sftp://username@server.com (no password)
2. Transfer Family calls API: GET /servers/server1/users/username/config
3. Lambda checks: SSH key in request matches stored public key
4. Lambda returns: { "Role": "arn:aws:iam::...", "PublicKeys": ["ssh-rsa..."] }
5. User authenticated and connected
```

### Scenario 3: Access Denied
```
1. User connects: sftp://username@server.com
2. Transfer Family calls API: GET /servers/server1/users/username/config
3. Lambda checks: Password doesn't match OR IP not allowed
4. Lambda returns: {} (empty response)
5. Transfer Family denies access
```

### Scenario 4: IP Restriction
```
1. User connects from 203.0.113.1
2. Lambda checks: IP 203.0.113.1 in allowed range 203.0.113.0/24
3. Lambda returns: User configuration
4. User authenticated successfully
```

## Deployment Options

### 🚀 Option 1: Local Development with LocalStack

Perfect for development, testing, and debugging without AWS costs.

```bash
# Start LocalStack
docker-compose up -d localstack

# Deploy to LocalStack
./localstack-deploy.sh

# Test the setup
./test-localstack.sh

# Test the API
python test-localstack-api.py --upload
```

### ☁️ Option 2: Production Deployment to AWS

For production use with full AWS services.

```bash
# Deploy to AWS
./deploy.sh

# Set up user authentication
./setup-secrets.sh --interactive
```

## Components

### 1. AWS Transfer Family Server
- Custom identity provider using Lambda and API Gateway
- User authentication against AWS Secrets Manager
- Supports both SFTP and FTP protocols

### 2. File Processing Lambda
- Triggers on S3 file uploads
- Extracts CSV metadata (row count, file size)
- Stores metadata in DynamoDB
- Creates CloudWatch metrics and logs

### 3. File Retrieval API
- REST API with API key authentication
- Returns presigned S3 URLs for file access
- Usage plans for rate limiting
- UUID-based file identification

## Features

- **Secure File Transfer**: SFTP/FTP with custom authentication
- **Automatic Processing**: CSV file metadata extraction
- **Scalable Storage**: S3 for files, DynamoDB for metadata
- **API Access**: RESTful API with authentication
- **Monitoring**: Comprehensive CloudWatch integration
- **Presigned URLs**: Secure, time-limited file access
- **Local Development**: Full LocalStack support

## Prerequisites

### For LocalStack Development
- Docker and Docker Compose
- Python 3.10+
- AWS CLI (for LocalStack interaction)

### For AWS Production
- AWS CLI configured
- AWS SAM CLI installed
- Python 3.10+
- Appropriate AWS permissions

## LocalStack Development

### Quick Start

1. **Start LocalStack**:
   ```bash
   docker-compose up -d localstack
   ```

2. **Deploy the stack**:
   ```bash
   ./localstack-deploy.sh
   ```

3. **Test the setup**:
   ```bash
   ./test-localstack.sh
   ```

4. **Test file upload and API**:
   ```bash
   python test-localstack-api.py --upload
   ```

### LocalStack Configuration

The LocalStack setup includes:
- **Endpoint**: `http://localhost:4566`
- **AWS Credentials**: `test`/`test`
- **Region**: `us-east-1`
- **Services**: Lambda, S3, DynamoDB, API Gateway, Secrets Manager, CloudWatch, Transfer

### LocalStack Commands

```bash
# Start LocalStack
docker-compose up -d localstack

# Stop LocalStack
docker-compose down

# View logs
docker-compose logs -f localstack

# Access web interface
open http://localhost:4566

# Test with AWS CLI
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=us-east-1
aws s3 ls --endpoint-url http://localhost:4566
```

## AWS Production Deployment

### Deployment Steps

1. **Deploy the CloudFormation stack**:
   ```bash
   aws cloudformation deploy \
     --template-file template.yml \
     --stack-name aws-lambda-ftp \
     --capabilities CAPABILITY_IAM \
     --parameter-overrides \
       CreateServer=true \
       TransferEndpointType=PUBLIC
   ```

2. **Configure Secrets Manager**:
   Create secrets for each user in format: `aws/transfer/{serverId}/{username}`

3. **Set up API keys**:
   Create API keys and usage plans in API Gateway console

## Usage

### File Upload
1. Connect to the SFTP server using provided credentials
2. Upload CSV files to the server
3. Files are automatically processed and stored

### File Retrieval
1. Get the UUID from DynamoDB or your application
2. Call the API with the UUID and API key
3. Receive a presigned URL for file access

## API Endpoints

### GET /files/{uuid}
Retrieve a file by UUID

**Headers:**
- `x-api-key`: Your API key

**Response:**
```json
{
  "uuid": "123e4567-e89b-12d3-a456-426614174000",
  "filePath": "s3://bucket/path/file.csv",
  "presignedUrl": "https://...",
  "timestamp": "2024-01-01T00:00:00Z",
  "fileSize": 1024,
  "rowCount": 100
}
```

## Configuration

### Environment Variables
- `DYNAMODB_TABLE`: DynamoDB table name
- `S3_BUCKET`: S3 bucket for file storage
- `SECRETS_MANAGER_REGION`: AWS region for secrets

### DynamoDB Schema
```json
{
  "uuid": "string (partition key)",
  "filePath": "string",
  "timestamp": "string",
  "fileSize": "number",
  "rowCount": "number",
  "originalFilename": "string"
}
```

## Monitoring

### CloudWatch Metrics
- `FilesProcessed`: Number of files processed
- `FileSize`: Size of processed files
- `ProcessingTime`: Time taken to process files
- `Errors`: Number of processing errors

### CloudWatch Logs
- File processing logs
- Authentication logs
- API access logs

## Security

- API key authentication for file retrieval
- IAM roles with least privilege
- Presigned URLs with expiration
- VPC support for private endpoints
- IP-based access control

## Cost Optimization

- S3 lifecycle policies for file retention
- DynamoDB on-demand billing
- CloudWatch log retention policies
- Lambda timeout optimization

## Development Workflow

### LocalStack Development
1. **Start LocalStack**: `docker-compose up -d localstack`
2. **Deploy**: `./localstack-deploy.sh`
3. **Test**: `./test-localstack.sh`
4. **Develop**: Make changes and redeploy
5. **Test API**: `python test-localstack-api.py`

### Production Deployment
1. **Test locally**: Use LocalStack first
2. **Deploy to AWS**: `./deploy.sh`
3. **Configure**: Set up users and API keys
4. **Monitor**: Check CloudWatch logs and metrics

## Troubleshooting

### LocalStack Issues
1. **LocalStack not starting**: Check Docker is running
2. **Deployment fails**: Check LocalStack logs with `docker-compose logs localstack`
3. **API not working**: Verify API Gateway deployment in LocalStack
4. **Lambda not processing**: Check Lambda logs in LocalStack

### AWS Issues
1. **Authentication failures**: Check Secrets Manager configuration
2. **File processing errors**: Verify CSV format and Lambda permissions
3. **API access denied**: Validate API key and usage plan
4. **S3 access issues**: Check IAM roles and bucket permissions

### Logs
- **LocalStack**: `docker-compose logs -f localstack`
- **AWS**: Check CloudWatch logs for each Lambda function
- **API Gateway**: Monitor access logs
- **Transfer Family**: Review server logs

## Support

For issues and questions:
1. Check logs first (LocalStack or CloudWatch)
2. Verify service permissions
3. Review this documentation
4. Contact your AWS administrator

## File Structure

```
aws-lambda-ftp/
├── src/                          # Lambda function source code
│   ├── identity_provider.py      # Transfer Family authentication
│   ├── file_processor.py         # CSV file processing
│   └── file_retrieval.py         # File retrieval API
├── template.yml                  # CloudFormation template
├── docker-compose.yml           # LocalStack configuration
├── deploy.sh                    # AWS deployment script
├── localstack-deploy.sh         # LocalStack deployment script
├── test-localstack.sh           # LocalStack testing script
├── test-localstack-api.py       # LocalStack API testing
├── setup-secrets.sh             # User authentication setup
├── requirements.txt             # Python dependencies
├── requirements-localstack.txt  # LocalStack dependencies
├── test-example.csv             # Sample test file
└── README.md                    # This file
``` 