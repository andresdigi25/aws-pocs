import json
import datetime
import os

def handler(event, context):
    """
    Health check endpoint for API Gateway
    Returns basic service status information
    """
    try:
        # Get environment information
        environment = os.environ.get('AWS_SAM_LOCAL', 'false')
        is_local = environment == 'true'
        
        # Create response
        response = {
            'status': 'healthy',
            'timestamp': datetime.datetime.now().isoformat(),
            'service': 'API Gateway Lambda Example',
            'environment': 'local' if is_local else 'aws',
            'function_name': context.function_name,
            'function_version': context.function_version,
            'memory_limit': context.memory_limit_in_mb,
            'remaining_time': context.get_remaining_time_in_millis()
        }
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token',
                'Access-Control-Allow-Methods': 'GET,POST,OPTIONS'
            },
            'body': json.dumps(response, indent=2)
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token',
                'Access-Control-Allow-Methods': 'GET,POST,OPTIONS'
            },
            'body': json.dumps({
                'status': 'error',
                'message': str(e),
                'timestamp': datetime.datetime.now().isoformat()
            }, indent=2)
        } 