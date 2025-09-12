import json
import boto3
import os
import logging
from datetime import datetime

# Configure structured logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    request_id = context.aws_request_id
    start_time = datetime.utcnow().isoformat()
    
    logger.info(json.dumps({
        'event': 'request_started',
        'requestId': request_id,
        'timestamp': start_time,
        'httpMethod': event.get('httpMethod', 'unknown')
    }))
    
    try:
        # Parse request body
        if 'body' in event:
            if isinstance(event['body'], str):
                # Fix escaped characters that LocalStack might add
                body_str = event['body'].replace('\\!', '!').replace('\\"', '"')
                body = json.loads(body_str)
            else:
                body = event['body']
        else:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'Missing request body'})
            }
        
        # Validate message
        if 'message' not in body:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'error': 'Message field is required',
                    'details': 'Request body must contain a "message" field'
                })
            }
        
        message = body['message']
        
        # Basic validation - message should not be empty and have reasonable length
        if not message or not isinstance(message, str) or len(message.strip()) == 0:
            logger.warning(json.dumps({
                'event': 'validation_failed',
                'requestId': request_id,
                'error': 'empty_message',
                'timestamp': datetime.utcnow().isoformat()
            }))
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'error': 'Message cannot be empty',
                    'details': 'Message field must be a non-empty string'
                })
            }
        
        # Validate message length (max 10KB)
        if len(message) > 10240:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'error': 'Message too long',
                    'details': f'Message length ({len(message)} chars) exceeds maximum of 10,240 characters'
                })
            }
        
        # Initialize SNS client for LocalStack
        try:
            # For Lambda running inside LocalStack, we don't need to specify endpoint_url
            sns_endpoint = os.environ.get('SNS_ENDPOINT')
            if sns_endpoint and sns_endpoint != 'http://127.0.0.1:4566':
                sns_client = boto3.client(
                    'sns',
                    endpoint_url=sns_endpoint,
                    region_name='us-east-1',
                    aws_access_key_id='test',
                    aws_secret_access_key='test'
                )
            else:
                # Use default endpoint for internal LocalStack communication
                sns_client = boto3.client(
                    'sns',
                    region_name='us-east-1',
                    aws_access_key_id='test',
                    aws_secret_access_key='test'
                )
        except Exception as sns_init_error:
            print(f"SNS client initialization error: {str(sns_init_error)}")
            return {
                'statusCode': 500,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'SNS service unavailable'})
            }
        
        # Get SNS topic ARN from environment
        topic_arn = os.environ.get('SNS_TOPIC_ARN')
        if not topic_arn:
            return {
                'statusCode': 500,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'SNS topic not configured'})
            }
        
        # Log successful validation
        logger.info(json.dumps({
            'event': 'message_validated',
            'requestId': request_id,
            'messageLength': len(message),
            'timestamp': datetime.utcnow().isoformat()
        }))

        # Publish message to SNS
        sns_message = {
            'message': message,
            'timestamp': context.aws_request_id,
            'source': 'api-gateway'
        }
        
        try:
            response = sns_client.publish(
                TopicArn=topic_arn,
                Message=json.dumps(sns_message),
                Subject='New message from API Gateway'
            )
            
            logger.info(json.dumps({
                'event': 'sns_publish_success',
                'requestId': request_id,
                'messageId': response['MessageId'],
                'topicArn': topic_arn,
                'timestamp': datetime.utcnow().isoformat()
            }))
            
        except Exception as sns_publish_error:
            logger.error(json.dumps({
                'event': 'sns_publish_failed',
                'requestId': request_id,
                'error': str(sns_publish_error),
                'timestamp': datetime.utcnow().isoformat()
            }))
            return {
                'statusCode': 500,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'Failed to publish message'})
            }
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'success': True,
                'message': 'Message validated and sent to SNS',
                'messageId': response['MessageId'],
                'details': {
                    'messageLength': len(message),
                    'timestamp': sns_message['timestamp'],
                    'topicArn': topic_arn
                }
            })
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': 'Internal server error'})
        }