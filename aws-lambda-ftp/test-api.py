#!/usr/bin/env python3
"""
Test script for the AWS Lambda FTP File Retrieval API
This script demonstrates how to use the API to retrieve files by UUID.
"""

import requests
import json
import sys
from datetime import datetime


def test_file_retrieval_api(api_url, api_key, uuid):
    """
    Test the file retrieval API by making a GET request.
    
    Args:
        api_url (str): Base URL of the API
        api_key (str): API key for authentication
        uuid (str): UUID of the file to retrieve
    
    Returns:
        dict: Response from the API
    """
    # Construct the full URL
    url = f"{api_url}{uuid}"
    
    # Set headers
    headers = {
        'x-api-key': api_key,
        'Content-Type': 'application/json'
    }
    
    print(f"Testing file retrieval API...")
    print(f"URL: {url}")
    print(f"UUID: {uuid}")
    print(f"API Key: {api_key[:10]}...")
    print("-" * 50)
    
    try:
        # Make the request
        response = requests.get(url, headers=headers)
        
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        print(f"Response Body: {response.text}")
        
        if response.status_code == 200:
            data = response.json()
            print("\n✅ Success! File information retrieved:")
            print(f"  UUID: {data.get('uuid')}")
            print(f"  File Path: {data.get('filePath')}")
            print(f"  Original Filename: {data.get('originalFilename')}")
            print(f"  File Size: {data.get('fileSize')} bytes")
            print(f"  Row Count: {data.get('rowCount')}")
            print(f"  Timestamp: {data.get('timestamp')}")
            print(f"  Expires In: {data.get('expiresIn')} seconds")
            print(f"  Presigned URL: {data.get('presignedUrl')[:50]}...")
            
            # Test the presigned URL
            test_presigned_url(data.get('presignedUrl'))
            
        else:
            print(f"\n❌ Error: {response.status_code}")
            try:
                error_data = response.json()
                print(f"Error Message: {error_data.get('error')}")
            except:
                print(f"Error Response: {response.text}")
        
        return response.json() if response.status_code == 200 else None
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return None


def test_presigned_url(presigned_url):
    """
    Test the presigned URL by making a HEAD request to check if it's accessible.
    
    Args:
        presigned_url (str): Presigned URL to test
    """
    if not presigned_url:
        print("❌ No presigned URL provided")
        return
    
    print(f"\n🔗 Testing presigned URL...")
    print(f"URL: {presigned_url[:50]}...")
    
    try:
        # Make a HEAD request to check if the URL is accessible
        response = requests.head(presigned_url, timeout=10)
        
        if response.status_code == 200:
            print("✅ Presigned URL is accessible!")
            print(f"  Content-Type: {response.headers.get('content-type')}")
            print(f"  Content-Length: {response.headers.get('content-length')}")
        else:
            print(f"❌ Presigned URL returned status code: {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Presigned URL test failed: {e}")


def main():
    """
    Main function to run the API test.
    """
    print("🚀 AWS Lambda FTP File Retrieval API Test")
    print("=" * 50)
    
    # Configuration - Update these values with your actual API details
    API_URL = "https://your-api-id.execute-api.us-east-1.amazonaws.com/prod/files/"
    API_KEY = "your-api-key-here"
    TEST_UUID = "123e4567-e89b-12d3-a456-426614174000"
    
    # Check if command line arguments are provided
    if len(sys.argv) >= 4:
        API_URL = sys.argv[1]
        API_KEY = sys.argv[2]
        TEST_UUID = sys.argv[3]
    else:
        print("⚠️  Using default values. To use custom values, run:")
        print("   python test-api.py <API_URL> <API_KEY> <UUID>")
        print("")
        print("Example:")
        print("   python test-api.py https://abc123.execute-api.us-east-1.amazonaws.com/prod/files/ my-api-key 123e4567-e89b-12d3-a456-426614174000")
        print("")
    
    # Run the test
    result = test_file_retrieval_api(API_URL, API_KEY, TEST_UUID)
    
    if result:
        print("\n🎉 Test completed successfully!")
    else:
        print("\n💥 Test failed!")
        sys.exit(1)


if __name__ == "__main__":
    main() 