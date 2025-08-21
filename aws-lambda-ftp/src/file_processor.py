import os
import json
import boto3
import uuid
import csv
import io
from datetime import datetime, timezone
from botocore.exceptions import ClientError


def lambda_handler(event, context):
    """
    Lambda function to process uploaded CSV files.
    This function is triggered by S3 ObjectCreated events and:
    1. Extracts file metadata (size, row count)
    2. Stores metadata in DynamoDB
    3. Creates CloudWatch metrics
    4. Logs processing information
    """
    print(f"Processing S3 event: {json.dumps(event)}")
    
    # Get environment variables
    dynamodb_table = os.environ['DYNAMODB_TABLE']
    s3_bucket = os.environ['S3_BUCKET']
    
    # Initialize AWS clients
    s3_client = boto3.client('s3')
    dynamodb_client = boto3.client('dynamodb')
    cloudwatch_client = boto3.client('cloudwatch')
    
    try:
        # Process each S3 record in the event
        for record in event['Records']:
            bucket_name = record['s3']['bucket']['name']
            object_key = record['s3']['object']['key']
            
            print(f"Processing file: s3://{bucket_name}/{object_key}")
            
            # Skip if not a CSV file
            if not object_key.lower().endswith('.csv'):
                print(f"Skipping non-CSV file: {object_key}")
                continue
            
            # Generate UUID for the file
            file_uuid = str(uuid.uuid4())
            
            # Get file metadata from S3
            file_metadata = get_file_metadata(s3_client, bucket_name, object_key)
            
            # Count rows in CSV file
            row_count = count_csv_rows(s3_client, bucket_name, object_key)
            
            # Prepare DynamoDB item
            timestamp = datetime.now(timezone.utc).isoformat()
            original_filename = os.path.basename(object_key)
            
            dynamodb_item = {
                'uuid': {'S': file_uuid},
                'filePath': {'S': f"s3://{bucket_name}/{object_key}"},
                'timestamp': {'S': timestamp},
                'fileSize': {'N': str(file_metadata['size'])},
                'rowCount': {'N': str(row_count)},
                'originalFilename': {'S': original_filename},
                'ttl': {'N': str(int(datetime.now(timezone.utc).timestamp()) + 31536000)}  # 1 year TTL
            }
            
            # Store metadata in DynamoDB
            store_metadata(dynamodb_client, dynamodb_table, dynamodb_item)
            
            # Create CloudWatch metrics
            create_metrics(cloudwatch_client, file_metadata['size'], row_count)
            
            # Log successful processing
            print(f"Successfully processed file: {object_key}")
            print(f"UUID: {file_uuid}")
            print(f"File size: {file_metadata['size']} bytes")
            print(f"Row count: {row_count}")
            
    except Exception as e:
        print(f"Error processing file: {str(e)}")
        # Create error metric
        create_error_metric(cloudwatch_client)
        raise
    
    return {
        'statusCode': 200,
        'body': json.dumps('File processing completed successfully')
    }


def get_file_metadata(s3_client, bucket_name, object_key):
    """
    Get file metadata from S3.
    """
    try:
        response = s3_client.head_object(Bucket=bucket_name, Key=object_key)
        return {
            'size': response['ContentLength'],
            'last_modified': response['LastModified'],
            'content_type': response.get('ContentType', 'application/octet-stream')
        }
    except ClientError as e:
        print(f"Error getting file metadata: {e}")
        raise


def count_csv_rows(s3_client, bucket_name, object_key):
    """
    Count the number of rows in a CSV file.
    """
    try:
        # Get the CSV file from S3
        response = s3_client.get_object(Bucket=bucket_name, Key=object_key)
        csv_content = response['Body'].read().decode('utf-8')
        
        # Count rows using CSV reader
        csv_reader = csv.reader(io.StringIO(csv_content))
        row_count = sum(1 for row in csv_reader)
        
        return row_count
        
    except ClientError as e:
        print(f"Error reading CSV file: {e}")
        raise
    except Exception as e:
        print(f"Error counting CSV rows: {e}")
        # Return 0 if we can't count rows
        return 0


def store_metadata(dynamodb_client, table_name, item):
    """
    Store file metadata in DynamoDB.
    """
    try:
        response = dynamodb_client.put_item(
            TableName=table_name,
            Item=item
        )
        print(f"Stored metadata in DynamoDB: {response}")
        return response
    except ClientError as e:
        print(f"Error storing metadata in DynamoDB: {e}")
        raise


def create_metrics(cloudwatch_client, file_size, row_count):
    """
    Create CloudWatch metrics for file processing.
    """
    try:
        # Create custom metrics
        cloudwatch_client.put_metric_data(
            Namespace='AWS-Lambda-FTP',
            MetricData=[
                {
                    'MetricName': 'FilesProcessed',
                    'Value': 1,
                    'Unit': 'Count',
                    'Timestamp': datetime.now(timezone.utc)
                },
                {
                    'MetricName': 'FileSize',
                    'Value': file_size,
                    'Unit': 'Bytes',
                    'Timestamp': datetime.now(timezone.utc)
                },
                {
                    'MetricName': 'RowCount',
                    'Value': row_count,
                    'Unit': 'Count',
                    'Timestamp': datetime.now(timezone.utc)
                }
            ]
        )
        print("Created CloudWatch metrics successfully")
    except ClientError as e:
        print(f"Error creating CloudWatch metrics: {e}")


def create_error_metric(cloudwatch_client):
    """
    Create CloudWatch error metric.
    """
    try:
        cloudwatch_client.put_metric_data(
            Namespace='AWS-Lambda-FTP',
            MetricData=[
                {
                    'MetricName': 'ProcessingErrors',
                    'Value': 1,
                    'Unit': 'Count',
                    'Timestamp': datetime.now(timezone.utc)
                }
            ]
        )
        print("Created error metric successfully")
    except ClientError as e:
        print(f"Error creating error metric: {e}") 