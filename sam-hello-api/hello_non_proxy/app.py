import json

def lambda_handler(event, context):
    name = event.get("name", "stranger")
    message = event.get("message", "")

    return {
        "statusCode": 200,
        "body": json.dumps({
            "integration": "non-proxy",
            "greeting": f"Hola {name}, tu mensaje es: {message}"
        })
    }
