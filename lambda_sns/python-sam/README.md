# Lambda SNS API - Python SAM

AWS Serverless Application Model (SAM) implementation of an API Gateway + Lambda + SNS integration using Python.

## Architecture

- **API Gateway**: REST API with POST endpoint at `/message`
- **Lambda Function**: Python 3.11 function that validates payloads and publishes to SNS
- **SNS Topic**: Receives and distributes messages

## Prerequisites

- AWS CLI configured
- SAM CLI installed
- Python 3.11+

## Setup

1. **Install SAM CLI** (if not already installed):
```bash
pip install aws-sam-cli
```

2. **Build the application**:
```bash
sam build
```

3. **Deploy the application**:
```bash
sam deploy --guided
```

For subsequent deployments:
```bash
sam deploy
```

## Local Development

### Run API locally:
```bash
sam local start-api
```

### Run tests:
```bash
pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

### Invoke function locally:
```bash
sam local invoke MessageProcessorFunction --event events/test-event.json
```

## API Usage

### Endpoint
POST `/message`

### Request Body
```json
{
  "message": "Your message content",
  "subject": "Optional subject",
  "metadata": {
    "key": "value"
  }
}
```

### Required Fields
- `message`: String containing the message content (cannot be empty)

### Optional Fields
- `subject`: String for the SNS message subject
- `metadata`: Object with additional key-value pairs

### Example Request
```bash
curl -X POST https://your-api-id.execute-api.region.amazonaws.com/dev/message \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello from API Gateway!",
    "subject": "Test Message",
    "metadata": {
      "source": "curl",
      "timestamp": "2024-01-01"
    }
  }'
```

## Response Format

### Success Response (200)
```json
{
  "success": true,
  "messageId": "12345678-1234-1234-1234-123456789abc",
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

### Error Response (400/405/500)
```json
{
  "error": "Error message describing what went wrong"
}
```

## Project Structure

```
python-sam/
├── src/
│   └── lambda/
│       ├── handler.py          # Lambda function code
│       └── requirements.txt    # Runtime dependencies
├── tests/
│   └── test_handler.py         # Unit tests
├── template.yaml               # SAM template
├── samconfig.toml             # SAM configuration
├── requirements-dev.txt       # Development dependencies
└── README.md                  # This file
```

## Key Features

- **Input Validation**: Robust JSON payload validation with detailed error messages
- **CORS Support**: Properly configured CORS headers for web applications
- **Error Handling**: Comprehensive error handling with appropriate HTTP status codes
- **Environment Variables**: Configurable SNS topic ARN via environment variables
- **Unit Tests**: Complete test coverage for validation and handler functions
- **Type Hints**: Full type annotations for better code quality

## Monitoring

After deployment, you can monitor your application using:

- **CloudWatch Logs**: Lambda function logs
- **CloudWatch Metrics**: API Gateway and Lambda metrics
- **X-Ray Tracing**: Distributed tracing (can be enabled in template.yaml)

## Cleanup

To delete the stack:
```bash
sam delete
```