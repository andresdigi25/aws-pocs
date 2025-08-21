# LocalStack CSV Reader API with CloudWatch Integration

This example demonstrates a complete serverless analytics pipeline using LocalStack with:

- **CSV Processing API** - Process CSV data and extract statistics
- **CloudWatch Integration** - Metrics collection and logging  
- **Metrics Query API** - Query CloudWatch data via API
- **API Security** - API keys, usage plans, and rate limiting
- **Real-time Analytics** - Track processing metrics over time

## Architecture

```mermaid
graph TB
    Client[Client Application]
    
    subgraph "LocalStack Environment"
        subgraph "API Gateway"
            AG[API Gateway<br/>- API Keys<br/>- Usage Plans<br/>- Rate Limiting]
            CSV_EP[POST /csv]
            METRICS_EP[GET /metrics]
        end
        
        subgraph "Lambda Functions"
            CSV_LAMBDA[CSV Processor Lambda<br/>- Parse CSV data<br/>- Calculate statistics<br/>- Send metrics to CloudWatch]
            METRICS_LAMBDA[Metrics Query Lambda<br/>- Query CloudWatch metrics<br/>- Retrieve log events<br/>- Generate summaries]
        end
        
        subgraph "CloudWatch"
            CW_METRICS[CloudWatch Metrics<br/>- TotalRows<br/>- ProcessingSuccess<br/>- DepartmentCount<br/>- AverageAge]
            CW_LOGS[CloudWatch Logs<br/>- Processing details<br/>- Timestamps<br/>- Statistics<br/>- Error tracking]
        end
        
        subgraph "Data"
            CSV_DATA[Embedded CSV Data<br/>Employee Records]
        end
    end
    
    %% Client connections
    Client -->|POST /csv<br/>x-api-key: xxx| AG
    Client -->|GET /metrics<br/>x-api-key: xxx| AG
    Client -.->|403 Forbidden<br/>without API key| AG
    
    %% API Gateway routing
    AG --> CSV_EP
    AG --> METRICS_EP
    CSV_EP -->|Invoke| CSV_LAMBDA
    METRICS_EP -->|Invoke| METRICS_LAMBDA
    
    %% Lambda data flow
    CSV_LAMBDA -->|Read| CSV_DATA
    CSV_LAMBDA -->|Send Metrics| CW_METRICS
    CSV_LAMBDA -->|Write Logs| CW_LOGS
    CSV_LAMBDA -->|Return| CSV_EP
    
    METRICS_LAMBDA -->|Query Metrics| CW_METRICS
    METRICS_LAMBDA -->|Query Logs| CW_LOGS
    METRICS_LAMBDA -->|Return| METRICS_EP
    
    %% Response flow
    CSV_EP -->|JSON Response<br/>+ Statistics| Client
    METRICS_EP -->|Metrics + Logs<br/>+ Summary| Client
    
    %% Styling
    classDef lambda fill:#ff9,stroke:#333,stroke-width:2px
    classDef cloudwatch fill:#9cf,stroke:#333,stroke-width:2px
    classDef apigateway fill:#f9f,stroke:#333,stroke-width:2px
    classDef client fill:#9f9,stroke:#333,stroke-width:2px
    
    class CSV_LAMBDA,METRICS_LAMBDA lambda
    class CW_METRICS,CW_LOGS cloudwatch
    class AG,CSV_EP,METRICS_EP apigateway
    class Client client
```

## Structure

```
├── docker-compose.yml              # LocalStack configuration
├── lambda/
│   ├── lambda_function.py          # CSV processing Lambda function
│   └── metrics_query_function.py   # CloudWatch metrics query Lambda function
├── data/
│   └── sample.csv                  # Sample CSV file
├── deploy.sh                       # Deployment script
├── test.sh                        # Test script
├── .gitignore                     # Git ignore file
└── README.md                      # This file
```

## Usage

1. **Start LocalStack:**
   ```bash
   docker-compose up -d
   ```

2. **Deploy the Lambda function and API Gateway:**
   ```bash
   ./deploy.sh
   ```
   
   The deployment script will output your API key and provide example curl commands.

3. **Test the API:**
   ```bash
   ./test.sh
   ```
   
   The test script will automatically test both authorized (with API key) and unauthorized (without API key) requests to verify security is working.

   Or manually test Lambda functions directly:
   ```bash
   # Test CSV processing
   curl -X POST "http://localhost:4566/2015-03-31/functions/csv-reader/invocations" \
     -H "Content-Type: application/json" \
     -d '{}'
   
   # Test metrics query
   curl -X POST "http://localhost:4566/2015-03-31/functions/metrics-query/invocations" \
     -H "Content-Type: application/json" \
     -d '{}'
   ```

## What it does

### CSV Processing Lambda (`/csv` endpoint)
- Processes CSV data (embedded in this demo)
- Returns the CSV data as JSON with row count and statistics
- Sends metrics to CloudWatch: total rows, average age, department counts
- Logs detailed processing information to CloudWatch Logs
- Handles errors gracefully and tracks error metrics

### Metrics Query Lambda (`/metrics` endpoint)
- Queries CloudWatch metrics and logs from the CSV processing function
- Returns aggregated statistics: total invocations, rows processed, processing times
- Provides department-wise breakdowns
- Shows recent log events and error rates

### CloudWatch Integration
- **Metrics**: `TotalRows`, `AverageAge`, `ProcessingSuccess`, `ProcessingError`, `DepartmentCount`
- **Logs**: Detailed processing logs with timestamps, statistics, and status
- **Namespace**: `CSVProcessor` for easy filtering

## Available Endpoints

- **POST /csv**: Process CSV data and return results (requires API key)
- **GET /metrics**: Query CloudWatch metrics and logs (requires API key)

## API Security

### API Keys and Usage Plans
The API is protected with API keys and usage plans:

- **Rate Limiting**: 50 requests per second
- **Burst Limit**: 100 requests  
- **Daily Quota**: 1000 requests per day
- **Authentication**: x-api-key header required

### Usage
The deployment script provides your API key, or you can retrieve it using:

```bash
# Get API ID and API key from the usage plan
API_ID=$(aws --endpoint-url=http://localhost:4566 apigateway get-rest-apis --region us-east-1 --query 'items[0].id' --output text)
USAGE_PLAN_ID=$(aws --endpoint-url=http://localhost:4566 apigateway get-usage-plans --region us-east-1 --query "items[?apiStages[0].apiId=='$API_ID'].id" --output text)
API_KEY=$(aws --endpoint-url=http://localhost:4566 apigateway get-usage-plan-keys --usage-plan-id $USAGE_PLAN_ID --region us-east-1 --query 'items[0].value' --output text)

# Use API key in requests:
curl -X POST http://localhost:4566/restapis/$API_ID/prod/_user_request_/csv \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{}'
  
curl -X GET http://localhost:4566/restapis/$API_ID/prod/_user_request_/metrics \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY"
```

### Security Testing
Requests without the API key will return `{"message": "Forbidden"}`:
```bash
# This will fail with 403 Forbidden
curl -X POST http://localhost:4566/restapis/$API_ID/prod/_user_request_/csv \
  -H "Content-Type: application/json" \
  -d '{}'
```

## Note on API Gateway

The Lambda functions work perfectly when invoked directly. API Gateway integration in LocalStack can sometimes have issues - if you encounter problems with the API Gateway endpoints, the direct Lambda invocation always works as shown in the test script.

## Clean up

```bash
docker-compose down
```