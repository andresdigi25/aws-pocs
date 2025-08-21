import os
import json
import boto3
from datetime import datetime, timezone
from botocore.exceptions import ClientError


def lambda_handler(event, context):
    """
    Lambda function to retrieve file information and generate presigned URLs.
    This function is called by API Gateway and:
    1. Retrieves file metadata from DynamoDB using UUID
    2. Generates a presigned URL for S3 access
    3. Returns file information and presigned URL
    """
    print(f"Processing request: {json.dumps(event)}")
    
    # Get environment variables
    dynamodb_table = os.environ['DYNAMODB_TABLE']
    s3_bucket = os.environ['S3_BUCKET']
    presigned_url_expiration = int(os.environ.get('PRESIGNED_URL_EXPIRATION', 3600))
    
    # Initialize AWS clients
    dynamodb_client = boto3.client('dynamodb')
    s3_client = boto3.client('s3')
    
    try:
        # Extract UUID from the event
        uuid_param = event.get('uuid')
        if not uuid_param:
            return create_error_response(400, "UUID parameter is required")
        
        print(f"Retrieving file with UUID: {uuid_param}")
        
        # Get file metadata from DynamoDB
        file_metadata = get_file_metadata(dynamodb_client, dynamodb_table, uuid_param)
        
        if not file_metadata:
            return create_error_response(404, f"File with UUID {uuid_param} not found")
        
        # Extract S3 information from file path
        s3_info = parse_s3_path(file_metadata['filePath'])
        if not s3_info:
            return create_error_response(500, "Invalid S3 file path in metadata")
        
        # Generate presigned URL
        presigned_url = generate_presigned_url(
            s3_client, 
            s3_info['bucket'], 
            s3_info['key'], 
            presigned_url_expiration
        )
        
        # Prepare response
        response_data = {
            'uuid': uuid_param,
            'filePath': file_metadata['filePath'],
            'presignedUrl': presigned_url,
            'timestamp': file_metadata['timestamp'],
            'fileSize': int(file_metadata['fileSize']),
            'rowCount': int(file_metadata['rowCount']),
            'originalFilename': file_metadata['originalFilename'],
            'expiresIn': presigned_url_expiration
        }
        
        print(f"Successfully generated presigned URL for UUID: {uuid_param}")
        
        return create_success_response(response_data)
        
    except Exception as e:
        print(f"Error processing request: {str(e)}")
        return create_error_response(500, f"Internal server error: {str(e)}")


def get_file_metadata(dynamodb_client, table_name, uuid):
    """
    Retrieve file metadata from DynamoDB.
    """
    try:
        response = dynamodb_client.get_item(
            TableName=table_name,
            Key={
                'uuid': {'S': uuid}
            }
        )
        
        if 'Item' not in response:
            print(f"No item found for UUID: {uuid}")
            return None
        
        # Convert DynamoDB item to regular dictionary
        item = response['Item']
        metadata = {}
        
        for key, value_dict in item.items():
            if 'S' in value_dict:
                metadata[key] = value_dict['S']
            elif 'N' in value_dict:
                metadata[key] = value_dict['N']
            elif 'BOOL' in value_dict:
                metadata[key] = value_dict['BOOL']
        
        print(f"Retrieved metadata: {metadata}")
        return metadata
        
    except ClientError as e:
        print(f"Error retrieving metadata from DynamoDB: {e}")
        raise


def parse_s3_path(s3_path):
    """
    Parse S3 path to extract bucket and key.
    Expected format: s3://bucket-name/path/to/file
    """
    try:
        if not s3_path.startswith('s3://'):
            print(f"Invalid S3 path format: {s3_path}")
            return None
        
        # Remove 's3://' prefix
        path_without_prefix = s3_path[5:]
        
        # Split by first slash to separate bucket and key
        parts = path_without_prefix.split('/', 1)
        
        if len(parts) != 2:
            print(f"Invalid S3 path structure: {s3_path}")
            return None
        
        bucket = parts[0]
        key = parts[1]
        
        return {
            'bucket': bucket,
            'key': key
        }
        
    except Exception as e:
        print(f"Error parsing S3 path: {e}")
        return None


def generate_presigned_url(s3_client, bucket, key, expiration):
    """
    Generate a presigned URL for S3 object access.
    """
    try:
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': bucket,
                'Key': key
            },
            ExpiresIn=expiration
        )
        
        print(f"Generated presigned URL for s3://{bucket}/{key}")
        return presigned_url
        
    except ClientError as e:
        print(f"Error generating presigned URL: {e}")
        raise


def create_success_response(data):
    """
    Create a successful API Gateway response.
    """
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token',
            'Access-Control-Allow-Methods': 'GET,OPTIONS'
        },
        'body': json.dumps(data, default=str)
    }


def create_error_response(status_code, message):
    """
    Create an error API Gateway response.
    """
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token',
            'Access-Control-Allow-Methods': 'GET,OPTIONS'
        },
        'body': json.dumps({
            'error': message,
            'timestamp': datetime.now(timezone.utc).isoformat()
        })
    } 