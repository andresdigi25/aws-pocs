import json
import csv
import os
import datetime
from typing import List, Dict, Any

def read_mapping_csv() -> List[Dict[str, str]]:
    """
    Read the mapping.csv file and return as list of dictionaries
    """
    mapping_file = os.environ.get('MAPPING_FILE', 'mapping.csv')
    # Look for the file in the same directory as the Lambda function
    file_path = os.path.join(os.path.dirname(__file__), mapping_file)
    
    data = []
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            csv_reader = csv.DictReader(file)
            for row in csv_reader:
                # Clean empty values - handle both string and list values
                cleaned_row = {}
                for k, v in row.items():
                    if isinstance(v, list):
                        # If it's a list, join with comma and strip
                        cleaned_row[k] = ', '.join(str(item).strip() for item in v if item)
                    elif isinstance(v, str):
                        # If it's a string, just strip
                        cleaned_row[k] = v.strip() if v else ''
                    else:
                        # For any other type, convert to string
                        cleaned_row[k] = str(v).strip() if v else ''
                data.append(cleaned_row)
    except FileNotFoundError:
        raise Exception(f"Mapping file not found: {file_path}")
    except Exception as e:
        raise Exception(f"Error reading mapping file: {str(e)}")
    
    return data

def handler(event, context):
    """
    Mapping data endpoint for API Gateway
    Returns the contents of mapping.csv as JSON
    """
    try:
        # Parse request body if provided
        request_body = {}
        if event.get('body'):
            try:
                request_body = json.loads(event['body'])
            except json.JSONDecodeError:
                return {
                    'statusCode': 400,
                    'headers': {
                        'Content-Type': 'application/json',
                        'Access-Control-Allow-Origin': '*',
                        'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token',
                        'Access-Control-Allow-Methods': 'GET,POST,OPTIONS'
                    },
                    'body': json.dumps({
                        'error': 'Invalid JSON in request body'
                    }, indent=2)
                }
        
        # Read mapping data
        mapping_data = read_mapping_csv()
        
        # Apply filters if provided in request body
        filtered_data = mapping_data
        if request_body.get('filters'):
            filters = request_body['filters']
            filtered_data = []
            
            for row in mapping_data:
                match = True
                for key, value in filters.items():
                    if key in row and row[key].lower() != value.lower():
                        match = False
                        break
                if match:
                    filtered_data.append(row)
        
        # Apply pagination if provided
        page = request_body.get('page', 1)
        page_size = request_body.get('page_size', 50)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        
        paginated_data = filtered_data[start_idx:end_idx]
        
        # Create response
        response = {
            'status': 'success',
            'timestamp': datetime.datetime.now().isoformat(),
            'total_records': len(filtered_data),
            'page': page,
            'page_size': page_size,
            'total_pages': (len(filtered_data) + page_size - 1) // page_size,
            'data': paginated_data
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