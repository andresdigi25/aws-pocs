# AWS Lambda SNS API POC

This repository contains two implementations of the same AWS architecture:
- API Gateway + Lambda + SNS integration
- POST endpoint for message validation and SNS publishing

## Implementations

### 1. TypeScript CDK (`typescript-cdk/`)
- **Framework**: AWS CDK (Cloud Development Kit)
- **Language**: TypeScript/Node.js
- **Runtime**: Node.js 18.x
- **Infrastructure**: Code-defined infrastructure

### 2. Python SAM (`python-sam/`)  
- **Framework**: AWS SAM (Serverless Application Model)
- **Language**: Python
- **Runtime**: Python 3.11
- **Infrastructure**: YAML template

## Architecture

Both implementations provide:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   API Gateway   │───▶│  Lambda Function │───▶│   SNS Topic     │
│                 │    │                 │    │                 │
│ POST /message   │    │ Validate Payload │    │ Distribute Msg  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## API Specification

### Endpoint
`POST /message`

### Request Body
```json
{
  "message": "Your message content",     // Required: string
  "subject": "Optional subject",         // Optional: string  
  "metadata": {                          // Optional: object
    "key": "value"
  }
}
```

### Response Format

**Success (200)**:
```json
{
  "success": true,
  "messageId": "sns-message-id",
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

**Error (400/405/500)**:
```json
{
  "error": "Error message"
}
```

## Quick Start

### TypeScript CDK
```bash
cd typescript-cdk
npm install
npm run build
npm run deploy
```

### Python SAM
```bash
cd python-sam
sam build
sam deploy --guided
```

## Features

Both implementations include:
- ✅ JSON payload validation
- ✅ CORS support  
- ✅ Error handling
- ✅ Environment variables
- ✅ Unit tests
- ✅ Documentation
- ✅ Proper IAM permissions

## Choose Your Implementation

| Feature | TypeScript CDK | Python SAM |
|---------|---------------|------------|
| Learning Curve | Medium | Easy |
| AWS Integration | Excellent | Good |
| Local Development | Good | Excellent |
| Type Safety | Excellent | Good |
| Community | Large | Large |
| Deployment | Complex | Simple |

See individual README files for detailed setup instructions.