#!/bin/bash

# Script para detener el API de FastAPI
# Uso: ./stop_api.sh

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="$PROJECT_DIR/.api.pid"

# Verificar si existe el archivo PID
if [ ! -f "$PID_FILE" ]; then
    echo "⚠️  No se encontró el archivo PID"
    echo "   El servidor no está corriendo o fue iniciado manualmente"

    # Buscar procesos uvicorn manualmente
    UVICORN_PIDS=$(pgrep -f "uvicorn app.main:app")
    if [ -n "$UVICORN_PIDS" ]; then
        echo ""
        echo "   Se encontraron procesos uvicorn corriendo:"
        ps -f -p $UVICORN_PIDS
        echo ""
        read -p "   ¿Deseas detenerlos? (y/n): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            kill $UVICORN_PIDS
            echo "✅ Procesos detenidos"
        fi
    fi
    exit 1
fi

# Leer el PID
PID=$(cat "$PID_FILE")

# Verificar si el proceso está corriendo
if ! ps -p "$PID" > /dev/null 2>&1; then
    echo "⚠️  El proceso con PID $PID no está corriendo"
    rm "$PID_FILE"
    exit 1
fi

# Detener el servidor
echo "🛑 Deteniendo servidor (PID: $PID)..."

# Intentar detener el proceso principal y sus hijos
CHILD_PIDS=$(pgrep -P "$PID")
kill "$PID" 2>/dev/null

# Esperar a que se detenga
sleep 2

# Verificar si se detuvo
if ps -p "$PID" > /dev/null 2>&1; then
    echo "   Forzando detención..."
    kill -9 "$PID" 2>/dev/null
    [ -n "$CHILD_PIDS" ] && kill -9 $CHILD_PIDS 2>/dev/null
fi

# Limpiar procesos uvicorn restantes
pkill -f "uvicorn app.main:app" 2>/dev/null

# Eliminar el archivo PID
rm "$PID_FILE"

echo "✅ Servidor detenido exitosamente"
