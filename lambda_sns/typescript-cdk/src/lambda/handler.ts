import { APIGatewayProxyEvent, APIGatewayProxyResult } from 'aws-lambda';
import { SNSClient, PublishCommand } from '@aws-sdk/client-sns';

const snsClient = new SNSClient({ region: process.env.AWS_REGION || 'us-east-1' });

interface PayloadSchema {
  message: string;
  subject?: string;
  metadata?: Record<string, any>;
}

function validatePayload(body: string): PayloadSchema {
  let parsed: any;
  
  try {
    parsed = JSON.parse(body);
  } catch (error) {
    throw new Error('Invalid JSON format');
  }

  if (!parsed.message || typeof parsed.message !== 'string') {
    throw new Error('Missing or invalid "message" field');
  }

  if (parsed.subject && typeof parsed.subject !== 'string') {
    throw new Error('Invalid "subject" field - must be string');
  }

  if (parsed.metadata && typeof parsed.metadata !== 'object') {
    throw new Error('Invalid "metadata" field - must be object');
  }

  return {
    message: parsed.message,
    subject: parsed.subject,
    metadata: parsed.metadata
  };
}

export const handler = async (event: APIGatewayProxyEvent): Promise<APIGatewayProxyResult> => {
  const headers = {
    'Content-Type': 'application/json',
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Access-Control-Allow-Methods': 'POST, OPTIONS'
  };

  try {
    if (event.httpMethod === 'OPTIONS') {
      return {
        statusCode: 200,
        headers,
        body: ''
      };
    }

    if (event.httpMethod !== 'POST') {
      return {
        statusCode: 405,
        headers,
        body: JSON.stringify({ error: 'Method not allowed' })
      };
    }

    if (!event.body) {
      return {
        statusCode: 400,
        headers,
        body: JSON.stringify({ error: 'Request body is required' })
      };
    }

    const payload = validatePayload(event.body);

    const snsMessage = {
      message: payload.message,
      timestamp: new Date().toISOString(),
      source: 'api-gateway',
      metadata: payload.metadata || {}
    };

    const publishCommand = new PublishCommand({
      TopicArn: process.env.SNS_TOPIC_ARN,
      Message: JSON.stringify(snsMessage),
      Subject: payload.subject || 'API Gateway Message'
    });

    const result = await snsClient.send(publishCommand);

    return {
      statusCode: 200,
      headers,
      body: JSON.stringify({
        success: true,
        messageId: result.MessageId,
        timestamp: snsMessage.timestamp
      })
    };

  } catch (error) {
    console.error('Error processing request:', error);
    
    return {
      statusCode: 400,
      headers,
      body: JSON.stringify({
        error: error instanceof Error ? error.message : 'Unknown error occurred'
      })
    };
  }
};