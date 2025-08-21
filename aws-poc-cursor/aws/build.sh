#!/bin/bash

# Build script for AWS SAM
# This script ensures the mapping.csv file is available in the src directory

echo "🔧 Building AWS SAM application..."

# Ensure mapping.csv is in src directory
if [ ! -f "src/mapping.csv" ]; then
    echo "📋 Copying mapping.csv to src directory..."
    cp mapping.csv src/mapping.csv
fi

# Build the SAM application
echo "🏗️ Running sam build..."
sam build

echo "✅ Build completed!" 