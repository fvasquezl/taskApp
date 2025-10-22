#!/bin/bash

# Script para iniciar el API de FastAPI
# Uso: ./start_api.sh

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PYTHON="$PROJECT_DIR/.venv/bin/python"
PID_FILE="$PROJECT_DIR/.api.pid"
LOG_FILE="$PROJECT_DIR/api.log"

# Verificar si el servidor ya está corriendo
if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if ps -p "$PID" > /dev/null 2>&1; then
        echo "⚠️  El servidor ya está corriendo (PID: $PID)"
        echo "   URL: http://127.0.0.1:8000"
        echo "   Docs: http://127.0.0.1:8000/docs"
        exit 1
    else
        # El PID file existe pero el proceso no está corriendo
        rm "$PID_FILE"
    fi
fi

# Iniciar el servidor
echo "🚀 Iniciando FastAPI..."
cd "$PROJECT_DIR"
nohup "$VENV_PYTHON" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 > "$LOG_FILE" 2>&1 &
SERVER_PID=$!

# Guardar el PID
echo $SERVER_PID > "$PID_FILE"

# Esperar un momento para verificar que inició correctamente
sleep 2

if ps -p $SERVER_PID > /dev/null 2>&1; then
    echo "✅ Servidor iniciado exitosamente!"
    echo "   PID: $SERVER_PID"
    echo "   URL: http://127.0.0.1:8000"
    echo "   Docs: http://127.0.0.1:8000/docs"
    echo "   Logs: $LOG_FILE"
    echo ""
    echo "   Para detener: ./stop_api.sh"
else
    echo "❌ Error al iniciar el servidor"
    rm "$PID_FILE"
    exit 1
fi
