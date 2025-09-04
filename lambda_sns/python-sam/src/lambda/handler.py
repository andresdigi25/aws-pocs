import json
import os
import boto3
from datetime import datetime
from typing import Dict, Any, Optional

sns_client = boto3.client('sns')

class ValidationError(Exception):
    pass

def validate_payload(body: str) -> Dict[str, Any]:
    """
    Validate the incoming JSON payload
    
    Args:
        body: JSON string from the request
        
    Returns:
        Dict containing validated payload
        
    Raises:
        ValidationError: If payload is invalid
    """
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError:
        raise ValidationError("Invalid JSON format")
    
    if not isinstance(parsed, dict):
        raise ValidationError("Payload must be a JSON object")
    
    # Required fields
    if 'message' not in parsed or not isinstance(parsed['message'], str):
        raise ValidationError('Missing or invalid "message" field')
    
    if not parsed['message'].strip():
        raise ValidationError('"message" field cannot be empty')
    
    # Optional fields validation
    if 'subject' in parsed and not isinstance(parsed['subject'], str):
        raise ValidationError('Invalid "subject" field - must be string')
    
    if 'metadata' in parsed and not isinstance(parsed['metadata'], dict):
        raise ValidationError('Invalid "metadata" field - must be object')
    
    return {
        'message': parsed['message'].strip(),
        'subject': parsed.get('subject'),
        'metadata': parsed.get('metadata', {})
    }

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda handler function
    
    Args:
        event: API Gateway proxy event
        context: Lambda context object
        
    Returns:
        API Gateway proxy response
    """
    headers = {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type',
        'Access-Control-Allow-Methods': 'POST, OPTIONS'
    }
    
    try:
        # Handle CORS preflight
        if event['httpMethod'] == 'OPTIONS':
            return {
                'statusCode': 200,
                'headers': headers,
                'body': ''
            }
        
        # Only allow POST method
        if event['httpMethod'] != 'POST':
            return {
                'statusCode': 405,
                'headers': headers,
                'body': json.dumps({'error': 'Method not allowed'})
            }
        
        # Check if body exists
        if not event.get('body'):
            return {
                'statusCode': 400,
                'headers': headers,
                'body': json.dumps({'error': 'Request body is required'})
            }
        
        # Validate payload
        payload = validate_payload(event['body'])
        
        # Create SNS message
        sns_message = {
            'message': payload['message'],
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'source': 'api-gateway',
            'metadata': payload['metadata']
        }
        
        # Publish to SNS
        response = sns_client.publish(
            TopicArn=os.environ['SNS_TOPIC_ARN'],
            Message=json.dumps(sns_message),
            Subject=payload['subject'] or 'API Gateway Message'
        )
        
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps({
                'success': True,
                'messageId': response['MessageId'],
                'timestamp': sns_message['timestamp']
            })
        }
        
    except ValidationError as e:
        return {
            'statusCode': 400,
            'headers': headers,
            'body': json.dumps({'error': str(e)})
        }
        
    except Exception as e:
        print(f"Error processing request: {str(e)}")
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({'error': 'Internal server error'})
        }