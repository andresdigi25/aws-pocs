lets build and app together

I want an app with the next aws services
API gateway
Lambda
cloudwatch logs
cloudwatch metrics
SQS

i want to 3 endpoints the apigateway
health
post endpoint to return the content of the mapping csv
an endpoint to return the logs and metrics from cloudwatch


There will be a lambda function that is called from the API endpoints. 
This lambda will return the mapping.csv file content.
Also will store logs and metrics in cloudwatch about the file processed. And will have a method to query the logs and return the metrics
Also will have another integration( different from the ones from the apigateway) with sqs. This integration will trigger the method that returns the data from the mapping file. To know which integration is calling the lamnbda(sqs or rest api) add information regarding this to the logs in cloudwatch and into the metrics
Everyyhing will run in docker with docker compose and using localstack
Create a script to automate the deployment to localstack(could be aws sam or batch script)
add a test script to test all the endpoints of the apigateway
add another test script to test the integration with sqs