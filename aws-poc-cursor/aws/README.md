# AWS API Gateway with Lambda Example

Este proyecto demuestra cómo crear una API REST usando AWS API Gateway integrado con Lambda functions usando AWS SAM (Serverless Application Model).

## Estructura del Proyecto

```
aws/
├── template.yaml          # SAM template
├── mapping.csv           # Datos de ejemplo (copia en src/)
├── requirements.txt      # Dependencias Python
├── README.md            # Este archivo
└── src/
    ├── health_check.py   # Lambda function para health check
    ├── mapping_data.py   # Lambda function para datos del CSV
    └── mapping.csv       # Datos de ejemplo (para Lambda)
```

## Endpoints

### 1. Health Check (GET /health)
Retorna información del estado del servicio:
- Status del servicio
- Timestamp
- Información del entorno (local/AWS)
- Detalles de la función Lambda

### 2. Mapping Data (POST /mapping)
Retorna los datos del archivo `mapping.csv` con soporte para:
- Filtrado por columnas
- Paginación
- Respuesta en formato JSON

## Requisitos Previos

1. **AWS CLI** instalado y configurado
2. **AWS SAM CLI** instalado
3. **Python 3.9+** instalado
4. **Docker** (para ejecutar localmente)

### Instalación de AWS SAM CLI

```bash
# macOS
brew install aws-sam-cli

# Linux
pip install aws-sam-cli

# Windows
# Descargar desde: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-cli-install-windows.html
```

## Ejecución Local

### 1. Construir la aplicación

```bash
cd aws
./build.sh
```

O manualmente:
```bash
cd aws
cp mapping.csv src/mapping.csv
sam build
```

### 2. Ejecutar localmente

```bash
sam local start-api
```

Esto iniciará la API en `http://localhost:3000`

### 3. Probar los endpoints

#### Health Check
```bash
curl http://localhost:3000/health
```

#### Mapping Data (todos los datos)
```bash
curl -X POST http://localhost:3000/mapping \
  -H "Content-Type: application/json" \
  -d '{}'
```

#### Mapping Data con filtros
```bash
curl -X POST http://localhost:3000/mapping \
  -H "Content-Type: application/json" \
  -d '{
    "filters": {
      "IC Channel": "Retail Pharmacy"
    },
    "page": 1,
    "page_size": 10
  }'
```

#### Mapping Data con paginación
```bash
curl -X POST http://localhost:3000/mapping \
  -H "Content-Type: application/json" \
  -d '{
    "page": 2,
    "page_size": 5
  }'
```

## Despliegue en AWS

### 1. Construir para producción

```bash
sam build
```

### 2. Desplegar

```bash
sam deploy --guided
```

Sigue las instrucciones interactivas para configurar:
- Stack name
- AWS Region
- Confirmar cambios

### 3. Obtener URLs de los endpoints

```bash
sam list endpoints
```

## Estructura de Respuestas

### Health Check Response
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00.123456",
  "service": "API Gateway Lambda Example",
  "environment": "local",
  "function_name": "HealthCheckFunction",
  "function_version": "$LATEST",
  "memory_limit": 128,
  "remaining_time": 29999
}
```

### Mapping Data Response
```json
{
  "status": "success",
  "timestamp": "2024-01-15T10:30:00.123456",
  "total_records": 95,
  "page": 1,
  "page_size": 50,
  "total_pages": 2,
  "data": [
    {
      "IC Channel": "Retail Pharmacy",
      "IC COT": "Chain Drug Store Pharmacy",
      "New Channel": "Retail Pharmacy",
      "New COT": "Retail Pharmacy",
      "Notes": "Leverage DEA, Taxonomy and Ship-to Junior Parent Address to Assign to more accurate COT (will likley map to retail or hospital outpatient)"
    }
  ]
}
```

## Características del Código

### Health Check Function (`health_check.py`)
- ✅ Manejo de errores robusto
- ✅ Información detallada del entorno
- ✅ Headers CORS configurados
- ✅ Respuesta JSON estructurada

### Mapping Data Function (`mapping_data.py`)
- ✅ Lectura de archivo CSV
- ✅ Filtrado por múltiples columnas
- ✅ Paginación configurable
- ✅ Validación de JSON
- ✅ Manejo de errores de archivo
- ✅ Headers CORS configurados

### SAM Template (`template.yaml`)
- ✅ Configuración de API Gateway
- ✅ Variables de entorno
- ✅ CORS habilitado
- ✅ Outputs para URLs
- ✅ Timeout configurado

## Comandos Útiles

```bash
# Ver logs en tiempo real
sam logs -n HealthCheckFunction --stack-name your-stack-name --tail

# Eliminar stack
sam delete --stack-name your-stack-name

# Validar template
sam validate

# Listar recursos
sam list resources --stack-name your-stack-name
```

## Troubleshooting

### Error: "Mapping file not found"
- Verifica que `mapping.csv` esté en el directorio raíz del proyecto
- Asegúrate de que el archivo tenga permisos de lectura

### Error: "Invalid JSON in request body"
- Verifica que el JSON en el body sea válido
- Usa comillas dobles para strings en JSON

### Error: Docker no está ejecutándose
- Inicia Docker Desktop
- Verifica que Docker esté funcionando: `docker --version`

## Próximos Pasos

1. **Autenticación**: Agregar AWS Cognito o API Keys
2. **Validación**: Implementar validación de esquemas con JSON Schema
3. **Caching**: Agregar CloudFront para caching
4. **Monitoreo**: Configurar CloudWatch alarms y dashboards
5. **Testing**: Agregar tests unitarios y de integración 