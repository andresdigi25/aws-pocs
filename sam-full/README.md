# AWS LocalStack Message API

Una aplicación serverless que utiliza AWS API Gateway, Lambda, y SNS corriendo completamente en LocalStack.

## ✨ Características

- ✅ Validación de mensajes con detalles específicos
- ✅ Límite de longitud de mensaje (10KB máximo)  
- ✅ Logging estructurado en JSON
- ✅ Respuestas detalladas con metadatos
- ✅ Manejo robusto de errores
- ✅ Soporte para caracteres especiales

## Arquitectura

```
API Gateway (POST /message) → Lambda (validación) → SNS (publicación)
```

## Componentes

- **API Gateway**: Expone un endpoint POST `/message`
- **Lambda Function**: Valida el mensaje y lo publica en SNS
- **SNS Topic**: Recibe y distribuye los mensajes validados

## Requisitos

- Docker y Docker Compose
- AWS CLI
- curl (para testing)

## Instalación y Uso

### 1. Iniciar LocalStack

```bash
docker-compose up -d
```

### 2. Desplegar la aplicación

```bash
./deploy.sh
```

### 3. Probar la API

```bash
./test-api.sh
```

O manualmente:

```bash
# Mensaje válido
curl -X POST http://localhost:4566/restapis/{API_ID}/dev/_user_request_/message \
    -H "Content-Type: application/json" \
    -d '{"message": "Hola Mundo!"}'

# Respuesta esperada:
# {"success": true, "message": "Message validated and sent to SNS", "messageId": "..."}
```

### 4. Ver mensajes en SNS (opcional)

```bash
# Suscribirse al topic para ver los mensajes
aws sns subscribe \
    --topic-arn arn:aws:sns:us-east-1:000000000000:message-topic \
    --protocol email \
    --notification-endpoint tu@email.com \
    --endpoint-url http://localhost:4566
```

## Estructura del Proyecto

```
.
├── docker-compose.yml      # Configuración de LocalStack
├── lambda/
│   ├── handler.py         # Función Lambda
│   └── requirements.txt   # Dependencias Python
├── deploy.sh              # Script de despliegue
├── test-api.sh           # Script de testing
└── README.md             # Documentación
```

## Validaciones

La función Lambda valida que:
- El campo `message` esté presente
- El mensaje no esté vacío
- El mensaje sea una cadena de texto válida  
- La longitud del mensaje no exceda 10,240 caracteres (10KB)

## Respuestas de la API

### ✅ Éxito (200)
```json
{
  "success": true,
  "message": "Message validated and sent to SNS",
  "messageId": "12345-abcd-...",
  "details": {
    "messageLength": 28,
    "timestamp": "request-id",
    "topicArn": "arn:aws:sns:..."
  }
}
```

### ❌ Errores (400/500)
```json
{
  "error": "Message cannot be empty",
  "details": "Message field must be a non-empty string"
}
```

## Scripts Disponibles

- `./deploy.sh` - Despliega todos los recursos
- `./test-api.sh` - Ejecuta tests completos de la API
- `./cleanup.sh` - Limpia recursos de AWS (mantiene LocalStack)

## Limpieza

Para limpiar recursos específicos:
```bash
./cleanup.sh
```

Para limpiar todo incluyendo LocalStack:
```bash
docker-compose down -v
```