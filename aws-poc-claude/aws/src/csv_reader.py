import json
import csv
import os
from io import StringIO

def lambda_handler(event, context):
    """
    Lambda function para leer datos del archivo mapping.csv
    Acepta parámetros POST para filtrar los datos
    """
    
    try:
        # Obtener el cuerpo de la petición POST
        body = {}
        if event.get('body'):
            if isinstance(event['body'], str):
                body = json.loads(event['body'])
            else:
                body = event['body']
        
        # Leer el archivo CSV
        csv_file_path = os.path.join(os.path.dirname(__file__), 'mapping.csv')
        
        if not os.path.exists(csv_file_path):
            return {
                "statusCode": 404,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token",
                    "Access-Control-Allow-Methods": "POST,OPTIONS"
                },
                "body": json.dumps({
                    "error": "mapping.csv file not found",
                    "message": "El archivo mapping.csv no existe en el directorio de la función"
                })
            }
        
        # Leer y procesar el CSV
        data = []
        with open(csv_file_path, 'r', encoding='utf-8') as file:
            csv_reader = csv.DictReader(file)
            for row in csv_reader:
                data.append(row)
        
        # Aplicar filtros si se proporcionan en el body
        filtered_data = data
        
        if body.get('filter_column') and body.get('filter_value'):
            filter_column = body['filter_column']
            filter_value = body['filter_value']
            
            filtered_data = [
                row for row in data 
                if row.get(filter_column) and str(row[filter_column]).lower() == str(filter_value).lower()
            ]
        
        # Limitar resultados si se especifica
        if body.get('limit'):
            try:
                limit = int(body['limit'])
                filtered_data = filtered_data[:limit]
            except ValueError:
                pass
        
        response_body = {
            "success": True,
            "total_records": len(data),
            "filtered_records": len(filtered_data),
            "filters_applied": {
                "filter_column": body.get('filter_column'),
                "filter_value": body.get('filter_value'),
                "limit": body.get('limit')
            },
            "data": filtered_data
        }
        
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token",
                "Access-Control-Allow-Methods": "POST,OPTIONS"
            },
            "body": json.dumps(response_body, ensure_ascii=False)
        }
        
    except json.JSONDecodeError as e:
        return {
            "statusCode": 400,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token",
                "Access-Control-Allow-Methods": "POST,OPTIONS"
            },
            "body": json.dumps({
                "error": "Invalid JSON",
                "message": f"Error parsing JSON body: {str(e)}"
            })
        }
    
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token",
                "Access-Control-Allow-Methods": "POST,OPTIONS"
            },
            "body": json.dumps({
                "error": "Internal server error",
                "message": str(e)
            })
        }