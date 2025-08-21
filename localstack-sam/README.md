# Local AWS App with LocalStack, SAM, and Docker Compose

This project demonstrates a local AWS-like stack using LocalStack, Docker Compose, AWS SAM, and Python Lambda. It provides API Gateway endpoints, Lambda integration, SQS triggers, and CloudWatch logging/metrics—all running locally.

## Prerequisites
- Docker & Docker Compose
- AWS SAM CLI (`sam`)
- AWS CLI (`aws`)
- Python 3.11+
- `jq` (for test scripts)
- **aws-sam-cli-local** (`samlocal`):
  ```sh
  pip install aws-sam-cli-local
  ```

## Project Structure
- `docker-compose.yml` — Runs LocalStack with required services
- `lambda/` — Python Lambda function and requirements
- `mapping.csv` — Data file used by Lambda
- `template.yaml` — AWS SAM template for resources
- `scripts/` — Deployment and test scripts

## Setup & Usage

### 1. Start LocalStack with Docker Compose
```sh
docker-compose up -d
```

### 2. (Optional) Install Python Dependencies for Lambda
If you add third-party dependencies to your Lambda, install them into the `lambda/` directory:
```sh
pip install -r lambda/requirements.txt -t lambda/
```
*Note: For this project, requirements installation is not needed unless you add extra packages. `boto3` is included by default in AWS Lambda and LocalStack.*

### 3. Deploy to LocalStack using samlocal
```sh
./scripts/deploy.sh
```
- This script sets up AWS credentials for LocalStack, builds, and deploys the stack to LocalStack at `http://localhost:4566` using `samlocal`.
- Wait for deployment to finish. Note the API URL and SQS Queue URL in the output.

### 4. Run API Gateway Endpoint Tests
Update `your_api_id` in `scripts/test_api.sh` with the actual API ID from the deployment output.
```sh
chmod +x scripts/test_api.sh
./scripts/test_api.sh
```

### 5. Run SQS Integration Test
```sh
chmod +x scripts/test_sqs.sh
./scripts/test_sqs.sh
```

## Notes
- The Lambda function reads `mapping.csv` and logs to CloudWatch.
- SQS messages trigger the Lambda and are logged as SQS source.
- All AWS resources are local to your machine via LocalStack.

## Troubleshooting
- Ensure all dependencies are installed and Docker is running.
- If you change Lambda code, re-run the deployment steps.
- For advanced debugging, check LocalStack logs: `docker logs localstack`
- For more details, see the [LocalStack AWS SAM integration docs](https://docs.localstack.cloud/aws/integrations/aws-native-tools/aws-sam/)

---
Happy local AWS development! 