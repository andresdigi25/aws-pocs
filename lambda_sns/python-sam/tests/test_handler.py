import json
import os
import pytest
from unittest.mock import Mock, patch
from src.lambda.handler import lambda_handler, validate_payload, ValidationError


class TestValidatePayload:
    def test_valid_payload_minimal(self):
        body = json.dumps({"message": "test message"})
        result = validate_payload(body)
        
        assert result['message'] == "test message"
        assert result['subject'] is None
        assert result['metadata'] == {}

    def test_valid_payload_complete(self):
        body = json.dumps({
            "message": "test message",
            "subject": "test subject",
            "metadata": {"key": "value"}
        })
        result = validate_payload(body)
        
        assert result['message'] == "test message"
        assert result['subject'] == "test subject"
        assert result['metadata'] == {"key": "value"}

    def test_invalid_json(self):
        with pytest.raises(ValidationError, match="Invalid JSON format"):
            validate_payload("invalid json")

    def test_missing_message(self):
        body = json.dumps({"subject": "test"})
        with pytest.raises(ValidationError, match='Missing or invalid "message" field'):
            validate_payload(body)

    def test_empty_message(self):
        body = json.dumps({"message": "   "})
        with pytest.raises(ValidationError, match='"message" field cannot be empty'):
            validate_payload(body)

    def test_invalid_subject_type(self):
        body = json.dumps({"message": "test", "subject": 123})
        with pytest.raises(ValidationError, match='Invalid "subject" field'):
            validate_payload(body)

    def test_invalid_metadata_type(self):
        body = json.dumps({"message": "test", "metadata": "invalid"})
        with pytest.raises(ValidationError, match='Invalid "metadata" field'):
            validate_payload(body)


class TestLambdaHandler:
    @pytest.fixture
    def mock_sns_client(self):
        with patch('src.lambda.handler.sns_client') as mock:
            mock.publish.return_value = {'MessageId': 'test-message-id'}
            yield mock

    @pytest.fixture
    def mock_env(self):
        with patch.dict(os.environ, {'SNS_TOPIC_ARN': 'arn:aws:sns:us-east-1:123456789012:test-topic'}):
            yield

    def test_options_request(self):
        event = {
            'httpMethod': 'OPTIONS',
            'body': None
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        assert response['body'] == ''
        assert 'Access-Control-Allow-Origin' in response['headers']

    def test_invalid_method(self):
        event = {
            'httpMethod': 'GET',
            'body': None
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 405
        assert 'Method not allowed' in response['body']

    def test_missing_body(self):
        event = {
            'httpMethod': 'POST',
            'body': None
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 400
        assert 'Request body is required' in response['body']

    def test_successful_post(self, mock_sns_client, mock_env):
        event = {
            'httpMethod': 'POST',
            'body': json.dumps({
                'message': 'test message',
                'subject': 'test subject'
            })
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        response_body = json.loads(response['body'])
        assert response_body['success'] is True
        assert response_body['messageId'] == 'test-message-id'
        assert 'timestamp' in response_body

    def test_validation_error(self):
        event = {
            'httpMethod': 'POST',
            'body': json.dumps({'invalid': 'payload'})
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 400
        assert 'Missing or invalid "message" field' in response['body']