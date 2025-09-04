# Lambda SNS API

AWS project that creates an API Gateway endpoint connected to a Lambda function that validates payloads and publishes messages to SNS.

## Architecture

- **API Gateway**: POST endpoint at `/message` for receiving data
- **Lambda Function**: Validates payload and publishes to SNS
- **SNS Topic**: Receives and distributes messages

## Setup

1. Install dependencies:
```bash
npm install
```

2. Build the project:
```bash
npm run build
```

3. Deploy to AWS:
```bash
npm run deploy
```

## API Usage

Send a POST request to the `/message` endpoint:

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
- `message`: String containing the message content

### Optional Fields
- `subject`: String for the SNS message subject
- `metadata`: Object with additional key-value pairs

## Response

Success response:
```json
{
  "success": true,
  "messageId": "sns-message-id",
  "timestamp": "2024-01-01T00:00:00.000Z"
}
```

Error response:
```json
{
  "error": "Error message"
}
```

## Development

- Build: `npm run build`
- Test: `npm test`
- Synthesize CDK: `npm run synth`
- Deploy: `npm run deploy`