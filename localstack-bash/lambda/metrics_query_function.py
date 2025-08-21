import json
import datetime
from datetime import timedelta

def lambda_handler(event, context):
    try:
        # Define time range for queries (last 1 hour)
        end_time = datetime.datetime.utcnow()
        start_time = end_time - timedelta(hours=1)
        
        metrics_data = {}
        logs_data = {}
        
        # Try to query CloudWatch (but don't fail if it doesn't work)
        try:
            import boto3
            cloudwatch = boto3.client('cloudwatch', endpoint_url='http://localstack:4566')
            logs_client = boto3.client('logs', endpoint_url='http://localstack:4566')
            
            # Get basic metrics
            response = cloudwatch.get_metric_statistics(
                Namespace='CSVProcessor',
                MetricName='TotalRows',
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=['Sum']
            )
            metrics_data['total_rows'] = response['Datapoints']
            
            response = cloudwatch.get_metric_statistics(
                Namespace='CSVProcessor',
                MetricName='ProcessingSuccess',
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=['Sum']
            )
            metrics_data['processing_success'] = response['Datapoints']
            
            # Get recent log events
            try:
                log_group_name = '/aws/lambda/csv-reader'
                response = logs_client.filter_log_events(
                    logGroupName=log_group_name,
                    startTime=int(start_time.timestamp() * 1000),
                    endTime=int(end_time.timestamp() * 1000),
                    limit=10
                )
                
                log_events = []
                for event in response['events']:
                    try:
                        log_data = json.loads(event['message'])
                        log_events.append(log_data)
                    except:
                        pass
                
                logs_data['recent_events'] = log_events
                logs_data['total_events'] = len(response['events'])
                
            except Exception as log_error:
                logs_data['error'] = str(log_error)
            
        except Exception as cw_error:
            metrics_data['error'] = str(cw_error)
            logs_data['error'] = str(cw_error)
        
        # Calculate simple summary
        summary = {
            'query_time': end_time.isoformat(),
            'metrics_available': bool(metrics_data and 'error' not in metrics_data),
            'logs_available': bool(logs_data and 'error' not in logs_data)
        }
        
        if logs_data.get('recent_events'):
            events = logs_data['recent_events']
            summary['total_invocations'] = len(events)
            summary['total_rows_processed'] = sum(e.get('total_rows', 0) for e in events)
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'message': 'CloudWatch data retrieved successfully',
                'query_time_range': {
                    'start': start_time.isoformat(),
                    'end': end_time.isoformat()
                },
                'metrics': metrics_data,
                'logs': logs_data,
                'summary': summary
            }, default=str)
        }
    
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e),
                'error_type': type(e).__name__
            })
        }