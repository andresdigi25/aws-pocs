# AWS API Gateway + Lambda Example

Este proyecto demuestra cómo integrar AWS API Gateway con funciones Lambda usando Python y AWS SAM para desarrollo local.

## Estructura del Proyecto

```
.
├── template.yaml          # Plantilla SAM para infraestructura
├── requirements.txt       # Dependencias Python
├── README.md             # Este archivo
└── src/
    ├── health_check.py   # Lambda para health check (GET)
    ├── csv_reader.py     # Lambda para leer CSV (POST)
    └── mapping.csv       # Archivo de datos de ejemplo
```

## Funcionalidades

### 1. Health Check Endpoint (GET /health)
- Endpoint simple que verifica el estado del servicio
- Retorna información de estado, timestamp y versión

### 2. CSV Data Endpoint (POST /data)
- Lee datos del archivo `mapping.csv`
- Permite filtrar datos por columna y valor
- Soporta límite de resultados

## Prerequisitos

1. **AWS CLI** configurado con credenciales
2. **AWS SAM CLI** instalado
3. **Docker** (para ejecución local)
4. **Python 3.9+**

### Instalación de AWS SAM CLI

```bash
# macOS
brew tap aws/tap
brew install aws-sam-cli

# Windows (usando chocolatey)
choco install aws-sam-cli

# Linux
pip install aws-sam-cli
```

## Ejecución Local

### 1. Construir el proyecto
```bash
sam build
```

### 2. Ejecutar localmente
```bash
sam local start-api
```

El API estará disponible en: `http://127.0.0.1:3000`

### 3. Probar los endpoints

#### Health Check
```bash
curl http://127.0.0.1:3000/health
```

Respuesta esperada:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:45.123Z",
  "service": "AWS Lambda API",
  "version": "1.0.0"
}
```

#### Obtener todos los datos del CSV
```bash
curl -X POST http://127.0.0.1:3000/data \
  -H "Content-Type: application/json" \
  -d '{}'
```

#### Filtrar datos por categoría
```bash
curl -X POST http://127.0.0.1:3000/data \
  -H "Content-Type: application/json" \
  -d '{
    "filter_column": "categoria",
    "filter_value": "Electrónicos"
  }'
```

#### Limitar resultados
```bash
curl -X POST http://127.0.0.1:3000/data \
  -H "Content-Type: application/json" \
  -d '{
    "limit": 3
  }'
```

#### Combinar filtros
```bash
curl -X POST http://127.0.0.1:3000/data \
  -H "Content-Type: application/json" \
  -d '{
    "filter_column": "disponible",
    "filter_value": "true",
    "limit": 5
  }'
```

## Despliegue a AWS

### 1. Desplegar el stack
```bash
sam deploy --guided
```

### 2. Obtener las URLs de los endpoints
Después del despliegue, SAM mostrará las URLs de los endpoints en la salida.

## Personalización

### Modificar el archivo CSV
Edita `src/mapping.csv` con tus propios datos. El formato debe mantener las columnas de encabezado.

### Agregar nuevas funciones Lambda
1. Crea un nuevo archivo Python en `src/`
2. Agrega la configuración en `template.yaml`
3. Define los eventos de API Gateway correspondientes

### Agregar dependencias
Si necesitas librerías adicionales:
1. Agrégalas a `requirements.txt`
2. Ejecuta `sam build` nuevamente

## Troubleshooting

### Error: "Port already in use"
```bash
# Cambiar el puerto
sam local start-api --port 3001
```

### Error: Docker no encontrado
Asegúrate de que Docker esté ejecutándose en tu sistema.

### Error de permisos
```bash
# En Linux/macOS, usar sudo si es necesario
sudo sam local start-api
```

## Logs y Debugging

### Ver logs en tiempo real
```bash
sam logs -n HealthCheckFunction --stack-name tu-stack-name --tail
```

### Invocar función específica
```bash
sam local invoke HealthCheckFunction
```

### Debug con eventos personalizados
```bash
sam local generate-event apigateway aws-proxy > event.json
sam local invoke CsvReaderFunction -e event.json
```

## Testing con Local Invoke

He agregado eventos JSON predefinidos y un script de pruebas para facilitar el testing:

### Eventos disponibles
```
events/
├── health-check-event.json         # Evento GET para health check
├── csv-reader-basic-event.json     # Evento POST sin filtros
└── csv-reader-filtered-event.json  # Evento POST con filtros
```

### Ejecutar pruebas individuales
```bash
# Health check
sam local invoke HealthCheckFunction -e events/health-check-event.json

# CSV reader sin filtros
sam local invoke CsvReaderFunction -e events/csv-reader-basic-event.json

# CSV reader con filtros
sam local invoke CsvReaderFunction -e events/csv-reader-filtered-event.json
```

### Script de pruebas automatizado
```bash
# Ejecutar todas las pruebas
./test-functions.sh
```

Este script ejecutará todas las funciones con diferentes eventos y mostrará los resultados de forma organizada.