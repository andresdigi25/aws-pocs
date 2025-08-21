#!/bin/bash

# Script para probar las funciones Lambda localmente usando sam local invoke

echo "🚀 Testing AWS Lambda Functions locally"
echo "======================================"

# Colores para output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Función para mostrar separadores
print_separator() {
    echo -e "\n${BLUE}----------------------------------------${NC}"
}

# Función para mostrar títulos
print_title() {
    echo -e "\n${GREEN}$1${NC}"
}

# Verificar que SAM esté instalado
if ! command -v sam &> /dev/null; then
    echo -e "${RED}Error: SAM CLI no está instalado${NC}"
    echo "Instala SAM CLI: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html"
    exit 1
fi

# Verificar que el proyecto esté construido
if [ ! -d ".aws-sam" ]; then
    echo -e "${BLUE}Construyendo el proyecto SAM...${NC}"
    sam build
    if [ $? -ne 0 ]; then
        echo -e "${RED}Error: No se pudo construir el proyecto${NC}"
        exit 1
    fi
fi

print_separator
print_title "🏥 Testing Health Check Function"
echo "Invocando HealthCheckFunction..."

sam local invoke HealthCheckFunction -e events/health-check-event.json

print_separator
print_title "📊 Testing CSV Reader Function - Basic (sin filtros)"
echo "Invocando CsvReaderFunction sin filtros..."

sam local invoke CsvReaderFunction -e events/csv-reader-basic-event.json

print_separator
print_title "🔍 Testing CSV Reader Function - Filtered (con filtros)"
echo "Invocando CsvReaderFunction con filtros..."

sam local invoke CsvReaderFunction -e events/csv-reader-filtered-event.json

print_separator
print_title "✅ Tests completados!"
echo ""
echo "Para más opciones de testing:"
echo "  - sam local start-api : Ejecutar API Gateway local"
echo "  - sam local invoke [FunctionName] : Invocar función específica"
echo "  - sam logs --tail : Ver logs en tiempo real"
echo ""