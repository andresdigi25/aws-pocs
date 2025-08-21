import os
import csv
import json
import boto3
import logging
from collections import Counter
from datetime import datetime, timedelta

def lambda_handler(event, context):
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Determine invocation source
    source = 'unknown'
    if 'Records' in event and event['Records'][0].get('eventSource') == 'aws:sqs':
        source = 'sqs'
    elif 'httpMethod' in event:
        source = 'apigateway'
    
    # Log invocation source and endpoint
    path = event.get('path', '') if source == 'apigateway' else 'sqs-trigger'
    logger.info(f"Lambda invoked by: {source}, endpoint: {path}")
    
    # Read mapping.csv
    mapping_path = os.path.join(os.path.dirname(__file__), '../mapping.csv')
    with open(mapping_path, newline='') as csvfile:
        reader = csv.DictReader(csvfile)
        mapping_data = list(reader)
    
    # Log every row of the CSV
    for idx, row in enumerate(mapping_data):
        logger.info(f"CSV Row {idx+1}: {row}")
    
    # Calculate metrics
    num_rows = len(mapping_data)
    ic_channels = [row['IC Channel'] for row in mapping_data if row['IC Channel']]
    unique_ic_channels = set(ic_channels)
    num_unique_ic_channels = len(unique_ic_channels)
    channel_counts = Counter(ic_channels)
    
    # Publish custom metrics
    cloudwatch = boto3.client('cloudwatch', endpoint_url=os.environ.get('LOCALSTACK_ENDPOINT'))
    metric_data = [
        {
            'MetricName': 'FileProcessed',
            'Dimensions': [{'Name': 'Source', 'Value': source}],
            'Value': 1,
            'Unit': 'Count'
        },
        {
            'MetricName': 'NumRows',
            'Value': num_rows,
            'Unit': 'Count'
        },
        {
            'MetricName': 'NumUniqueICChannels',
            'Value': num_unique_ic_channels,
            'Unit': 'Count'
        }
    ]
    # Add per-channel metrics
    for channel, count in channel_counts.items():
        metric_data.append({
            'MetricName': 'ICChannelCount',
            'Dimensions': [{'Name': 'ICChannel', 'Value': channel}],
            'Value': count,
            'Unit': 'Count'
        })
    cloudwatch.put_metric_data(Namespace='MappingApp', MetricData=metric_data)
    
    # Handle API Gateway endpoints
    if source == 'apigateway':
        if path == '/health':
            logger.info("/health endpoint called")
            return {'statusCode': 200, 'body': json.dumps({'status': 'ok'})}
        elif path == '/mapping':
            logger.info("/mapping endpoint called")
            return {'statusCode': 200, 'body': json.dumps({'mapping': mapping_data})}
        elif path == '/cloudwatch':
            logger.info("/cloudwatch endpoint called")
            # Fetch logs from CloudWatch Logs
            logs_client = boto3.client('logs', endpoint_url=os.environ.get('LOCALSTACK_ENDPOINT'))
            log_group_name = f"/aws/lambda/MappingFunction"
            logs = []
            try:
                streams_resp = logs_client.describe_log_streams(logGroupName=log_group_name, orderBy='LastEventTime', descending=True, limit=1)
                if streams_resp['logStreams']:
                    log_stream_name = streams_resp['logStreams'][0]['logStreamName']
                    events_resp = logs_client.get_log_events(logGroupName=log_group_name, logStreamName=log_stream_name, limit=20)
                    logs = [event['message'] for event in events_resp['events']]
            except Exception as e:
                logs = [f"Error fetching logs: {str(e)}"]
            # Fetch metrics from CloudWatch
            metrics = {}
            try:
                now = datetime.utcnow()
                start_time = int((now - timedelta(hours=1)).timestamp())
                end_time = int(now.timestamp())
                # Get NumRows metric
                num_rows_resp = cloudwatch.get_metric_statistics(
                    Namespace='MappingApp',
                    MetricName='NumRows',
                    StartTime=datetime.utcfromtimestamp(start_time),
                    EndTime=datetime.utcfromtimestamp(end_time),
                    Period=60*60,
                    Statistics=['Maximum']
                )
                metrics['NumRows'] = num_rows_resp['Datapoints'][0]['Maximum'] if num_rows_resp['Datapoints'] else None
                # Get NumUniqueICChannels metric
                unique_ic_resp = cloudwatch.get_metric_statistics(
                    Namespace='MappingApp',
                    MetricName='NumUniqueICChannels',
                    StartTime=datetime.utcfromtimestamp(start_time),
                    EndTime=datetime.utcfromtimestamp(end_time),
                    Period=60*60,
                    Statistics=['Maximum']
                )
                metrics['NumUniqueICChannels'] = unique_ic_resp['Datapoints'][0]['Maximum'] if unique_ic_resp['Datapoints'] else None
                # Get ICChannelCount metrics
                metrics['ICChannelCounts'] = {}
                for channel in unique_ic_channels:
                    channel_resp = cloudwatch.get_metric_statistics(
                        Namespace='MappingApp',
                        MetricName='ICChannelCount',
                        Dimensions=[{'Name': 'ICChannel', 'Value': channel}],
                        StartTime=datetime.utcfromtimestamp(start_time),
                        EndTime=datetime.utcfromtimestamp(end_time),
                        Period=60*60,
                        Statistics=['Maximum']
                    )
                    metrics['ICChannelCounts'][channel] = channel_resp['Datapoints'][0]['Maximum'] if channel_resp['Datapoints'] else None
            except Exception as e:
                metrics['error'] = str(e)
            return {'statusCode': 200, 'body': json.dumps({'metrics': metrics, 'logs': logs})}
        else:
            return {'statusCode': 404, 'body': 'Not found'}
    # Handle SQS event
    elif source == 'sqs':
        logger.info("SQS trigger called")
        return {'statusCode': 200, 'body': json.dumps({'mapping': mapping_data, 'source': 'sqs'})}
    else:
        return {'statusCode': 400, 'body': 'Unknown event source'} 