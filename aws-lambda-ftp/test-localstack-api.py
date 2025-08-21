#!/usr/bin/env python3
"""
LocalStack API Testing Script for AWS Lambda FTP Service
This script tests the file retrieval API in LocalStack environment.
"""

import requests
import json
import boto3
import sys
from datetime import datetime


def test_localstack_api():
    """
    Test the file retrieval API in LocalStack environment.
    """
    # LocalStack configuration
    LOCALSTACK_ENDPOINT = "http://localhost:4566"
    REGION = "us-east-1"
    STACK_NAME = "aws-lambda-ftp-local"
    
    # Set up boto3 client for LocalStack
    session = boto3.Session(
        aws_access_key_id='test',
        aws_secret_access_key='test',
        region_name=REGION
    )
    
    # Create clients with LocalStack endpoint
    dynamodb = session.client('dynamodb', endpoint_url=LOCALSTACK_ENDPOINT)
    apigateway = session.client('apigateway', endpoint_url=LOCALSTACK_ENDPOINT)
    s3 = session.client('s3', endpoint_url=LOCALSTACK_ENDPOINT)
    
    print("🧪 LocalStack API Testing")
    print("=" * 50)
    
    try:
        # Step 1: Check if we have files in DynamoDB
        print("📋 Step 1: Checking DynamoDB for processed files...")
        table_name = f"{STACK_NAME}-files"
        
        response = dynamodb.scan(TableName=table_name)
        items = response.get('Items', [])
        
        if not items:
            print("❌ No files found in DynamoDB. Please upload a file first.")
            print("   You can upload a test file using:")
            print(f"   aws s3 cp test-example.csv s3://{STACK_NAME}-files/ --endpoint-url {LOCALSTACK_ENDPOINT}")
            return False
        
        print(f"✅ Found {len(items)} files in DynamoDB")
        
        # Get the first file's UUID
        file_uuid = items[0]['uuid']['S']
        print(f"   Testing with UUID: {file_uuid}")
        
        # Step 2: Find the API Gateway
        print("\n🌐 Step 2: Finding API Gateway...")
        apis = apigateway.get_rest_apis()
        file_retrieval_api = None
        
        for api in apis['items']:
            if 'File Retrieval API' in api['name']:
                file_retrieval_api = api
                break
        
        if not file_retrieval_api:
            print("❌ File Retrieval API not found")
            return False
        
        api_id = file_retrieval_api['id']
        print(f"✅ Found API Gateway: {api_id}")
        
        # Step 3: Get API key
        print("\n🔑 Step 3: Getting API key...")
        api_keys = apigateway.get_api_keys()
        
        if not api_keys['items']:
            print("❌ No API keys found")
            return False
        
        api_key = api_keys['items'][0]['id']
        print(f"✅ Found API key: {api_key}")
        
        # Step 4: Test the API
        print("\n🚀 Step 4: Testing file retrieval API...")
        api_url = f"{LOCALSTACK_ENDPOINT}/restapis/{api_id}/prod/files/{file_uuid}"
        
        headers = {
            'x-api-key': api_key,
            'Content-Type': 'application/json'
        }
        
        print(f"   URL: {api_url}")
        print(f"   Headers: {headers}")
        
        response = requests.get(api_url, headers=headers)
        
        print(f"   Status Code: {response.status_code}")
        print(f"   Response: {response.text}")
        
        if response.status_code == 200:
            data = response.json()
            print("\n✅ API test successful!")
            print(f"   UUID: {data.get('uuid')}")
            print(f"   File Path: {data.get('filePath')}")
            print(f"   Original Filename: {data.get('originalFilename')}")
            print(f"   File Size: {data.get('fileSize')} bytes")
            print(f"   Row Count: {data.get('rowCount')}")
            print(f"   Timestamp: {data.get('timestamp')}")
            print(f"   Expires In: {data.get('expiresIn')} seconds")
            
            # Step 5: Test presigned URL
            presigned_url = data.get('presignedUrl')
            if presigned_url:
                print(f"\n🔗 Step 5: Testing presigned URL...")
                print(f"   URL: {presigned_url[:50]}...")
                
                presigned_response = requests.head(presigned_url, timeout=10)
                if presigned_response.status_code == 200:
                    print("✅ Presigned URL is accessible!")
                    print(f"   Content-Type: {presigned_response.headers.get('content-type')}")
                    print(f"   Content-Length: {presigned_response.headers.get('content-length')}")
                else:
                    print(f"❌ Presigned URL returned status code: {presigned_response.status_code}")
            
            return True
        else:
            print(f"❌ API test failed with status code: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error during testing: {str(e)}")
        return False


def upload_test_file():
    """
    Upload a test file to S3 to trigger the file processing.
    """
    LOCALSTACK_ENDPOINT = "http://localhost:4566"
    STACK_NAME = "aws-lambda-ftp-local"
    
    session = boto3.Session(
        aws_access_key_id='test',
        aws_secret_access_key='test',
        region_name='us-east-1'
    )
    
    s3 = session.client('s3', endpoint_url=LOCALSTACK_ENDPOINT)
    
    try:
        print("📤 Uploading test file to S3...")
        bucket_name = f"{STACK_NAME}-files"
        
        # Upload the test CSV file
        s3.upload_file('test-example.csv', bucket_name, f'test-upload-{datetime.now().strftime("%Y%m%d-%H%M%S")}.csv')
        
        print("✅ Test file uploaded successfully!")
        print("   Waiting 10 seconds for Lambda to process the file...")
        
        import time
        time.sleep(10)
        
        return True
        
    except Exception as e:
        print(f"❌ Error uploading test file: {str(e)}")
        return False


def main():
    """
    Main function to run the LocalStack API test.
    """
    print("🚀 LocalStack API Testing for AWS Lambda FTP Service")
    print("=" * 60)
    
    # Check command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == "--upload":
        success = upload_test_file()
        if success:
            print("\n🔄 Now testing the API...")
            test_localstack_api()
    else:
        # Just test the API
        test_localstack_api()
    
    print("\n" + "=" * 60)
    print("🎉 LocalStack API testing completed!")


if __name__ == "__main__":
    main() 