import * as cdk from '@aws-cdk/core';
import * as lambda from '@aws-cdk/aws-lambda';
import * as apigateway from '@aws-cdk/aws-apigateway';
import * as sns from '@aws-cdk/aws-sns';
import * as iam from '@aws-cdk/aws-iam';
import * as path from 'path';

export class LambdaSnsApiStack extends cdk.Stack {
  constructor(scope: cdk.Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // Create SNS Topic
    const topic = new sns.Topic(this, 'MessageTopic', {
      topicName: 'lambda-api-messages',
      displayName: 'Lambda API Messages Topic'
    });

    // Create Lambda function
    const lambdaFunction = new lambda.Function(this, 'MessageProcessor', {
      runtime: lambda.Runtime.NODEJS_18_X,
      handler: 'handler.handler',
      code: lambda.Code.fromAsset(path.join(__dirname, '../dist/lambda')),
      environment: {
        SNS_TOPIC_ARN: topic.topicArn,
        AWS_REGION: this.region
      },
      timeout: cdk.Duration.seconds(30),
      memorySize: 256
    });

    // Grant Lambda permission to publish to SNS
    topic.grantPublish(lambdaFunction);

    // Create API Gateway
    const api = new apigateway.RestApi(this, 'MessageApi', {
      restApiName: 'Lambda SNS Message API',
      description: 'API Gateway for processing messages and publishing to SNS',
      defaultCorsPreflightOptions: {
        allowOrigins: apigateway.Cors.ALL_ORIGINS,
        allowMethods: apigateway.Cors.ALL_METHODS,
        allowHeaders: ['Content-Type', 'Authorization']
      }
    });

    // Create Lambda integration
    const lambdaIntegration = new apigateway.LambdaIntegration(lambdaFunction, {
      requestTemplates: { 'application/json': '{ "statusCode": "200" }' }
    });

    // Add POST method to /message endpoint
    const messageResource = api.root.addResource('message');
    messageResource.addMethod('POST', lambdaIntegration);
    messageResource.addMethod('OPTIONS', lambdaIntegration);

    // Output important information
    new cdk.CfnOutput(this, 'ApiGatewayUrl', {
      value: api.url,
      description: 'API Gateway endpoint URL'
    });

    new cdk.CfnOutput(this, 'SNSTopicArn', {
      value: topic.topicArn,
      description: 'SNS Topic ARN'
    });

    new cdk.CfnOutput(this, 'LambdaFunctionArn', {
      value: lambdaFunction.functionArn,
      description: 'Lambda Function ARN'
    });
  }
}