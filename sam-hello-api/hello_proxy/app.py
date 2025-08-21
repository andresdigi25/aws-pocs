import json

def lambda_handler(event, context):
    name = event.get("queryStringParameters", {}).get("name", "stranger")
    body = json.loads(event.get("body", "{}"))
    message = body.get("message", "")

    return {
        "statusCode": 200,
        "body": json.dumps({
            "integration": "proxy",
            "greeting": f"Hola {name}, tu mensaje es: {message}"
        })
    }
