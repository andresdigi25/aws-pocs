import json
import csv
import io
import datetime
from collections import Counter

def lambda_handler(event, context):
    try:
        # For this demo, we'll use embedded CSV data
        csv_content = """IC Channel,IC COT,New Channel,New COT,Notes
Retail Pharmacy,Chain Drug Store Pharmacy,Retail Pharmacy,Retail Pharmacy,Leverage DEA, Taxonomy and Ship-to Junior Parent Address to Assign to more accurate COT (will likley map to retail or hospital outpatient)
Retail Pharmacy,Chain Drug Store Warehouse,Retail Pharmacy,Retail Pharmacy,
Retail Pharmacy,Food Store Pharmacy,Retail Pharmacy,Retail Pharmacy,
Retail Pharmacy,Food Store Warehouse,Retail Pharmacy,Retail Pharmacy,
Retail Pharmacy,Independent Pharmacy,Retail Pharmacy,Retail Pharmacy,Leverage DEA, Taxonomy and Ship-to Junior Parent Address to Assign to more accurate COT (will likley map to hospital outpatient, retail, or community clinic)
Retail Pharmacy,Independent Pharmacy Distributors,Miscellaneous,Wholesaler,
Retail Pharmacy,Mass Merchant Pharmacy,Retail Pharmacy,Retail Pharmacy,
Retail Pharmacy,Retail Pharmacy in Hospital,Retail Pharmacy,Retail Pharmacy in Hospital,
Retail Pharmacy,Specialty Accredited Retail Pharmacy,Retail Pharmacy,Retail Pharmacy,
Mail Order,Chain Owned Specialty Pharmacy,Mail Order,Specialty Pharmacy,
Mail Order,Hospital/Health System Specialty Pharmacy,Non-Federal Hospital,Hospital Outpatient,
Mail Order,Internet Pharmacy,Mail Order,Mail Order Pharmacy,
Mail Order,Mail Order Pharmacy,Mail Order,Mail Order Pharmacy,"""
        
        # Parse CSV content
        csv_data = []
        csv_file = io.StringIO(csv_content)
        reader = csv.DictReader(csv_file)
        for row in reader:
            csv_data.append(row)
        
        # Calculate statistics
        total_rows = len(csv_data)
        channels = Counter(row['IC Channel'] for row in csv_data)
        cots = Counter(row['IC COT'] for row in csv_data)
        
        # Try to send CloudWatch metrics (but don't fail if it doesn't work)
        cloudwatch_success = False
        try:
            import boto3
            cloudwatch = boto3.client('cloudwatch', endpoint_url='http://localstack:4566')
            
            # Send basic metrics
            cloudwatch.put_metric_data(
                Namespace='CSVProcessor',
                MetricData=[
                    {
                        'MetricName': 'TotalRows',
                        'Value': total_rows,
                        'Unit': 'Count'
                    },
                    {
                        'MetricName': 'ProcessingSuccess',
                        'Value': 1,
                        'Unit': 'Count'
                    }
                ]
            )
            
            # Create simple log entry
            log_entry = {
                'timestamp': datetime.datetime.utcnow().isoformat(),
                'total_rows': total_rows,
                'channels': dict(channels),
                'cots': dict(cots),
                'status': 'success'
            }
            
            # Try to log (create group/stream if needed)
            logs_client = boto3.client('logs', endpoint_url='http://localstack:4566')
            log_group_name = '/aws/lambda/csv-reader'
            
            try:
                logs_client.create_log_group(logGroupName=log_group_name)
            except:
                pass
            
            # Send log event
            logs_client.put_log_events(
                logGroupName=log_group_name,
                logStreamName='csv-processing',
                logEvents=[
                    {
                        'timestamp': int(datetime.datetime.utcnow().timestamp() * 1000),
                        'message': json.dumps(log_entry)
                    }
                ]
            )
            cloudwatch_success = True
            
        except Exception as cw_error:
            print(f"CloudWatch error (non-fatal): {cw_error}")
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'message': 'CSV data read successfully',
                'data': csv_data,
                'total_rows': total_rows,
                'statistics': {
                'channels': dict(channels),
                'cots': dict(cots),
                },
                'cloudwatch_logged': cloudwatch_success
            })
        }
    
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e),
                'error_type': type(e).__name__
            })
        }