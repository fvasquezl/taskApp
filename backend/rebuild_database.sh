#!/bin/bash
# Script para reconstruir la base de datos desde cero

echo "=========================================="
echo "Reconstruyendo Base de Datos - Tasks"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Paso 1: Borrar y recrear la base de datos
echo -e "${YELLOW}Paso 1: Borrando y recreando base de datos...${NC}"
mariadb -u homestead -psecret <<EOF
DROP DATABASE IF EXISTS Tasks;
CREATE DATABASE Tasks CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EOF

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Base de datos recreada${NC}"
else
    echo -e "${RED}✗ Error al recrear base de datos${NC}"
    exit 1
fi

echo ""
echo -e "${YELLOW}Paso 2: Borrando migraciones anteriores de Alembic...${NC}"
cd /home/fvasquez/Code/FastApi/tasks
rm -rf alembic/versions/*
echo -e "${GREEN}✓ Migraciones antiguas eliminadas${NC}"

echo ""
echo -e "${YELLOW}Paso 3: Activando entorno virtual...${NC}"
source .venv/bin/activate

echo ""
echo -e "${YELLOW}Paso 4: Creando nueva migración...${NC}"
alembic revision --autogenerate -m "Initial schema - rebuild"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Migración creada${NC}"
else
    echo -e "${RED}✗ Error al crear migración${NC}"
    exit 1
fi

echo ""
echo -e "${YELLOW}Paso 5: Aplicando migración...${NC}"
alembic upgrade head

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Tablas creadas${NC}"
else
    echo -e "${RED}✗ Error al crear tablas${NC}"
    exit 1
fi

echo ""
echo -e "${YELLOW}Paso 6: Insertando datos iniciales...${NC}"
python -m app.seed_data

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Datos iniciales cargados${NC}"
else
    echo -e "${RED}✗ Error al cargar datos${NC}"
    exit 1
fi

echo ""
echo -e "${GREEN}==========================================${NC}"
echo -e "${GREEN}¡Base de datos reconstruida exitosamente!${NC}"
echo -e "${GREEN}==========================================${NC}"
echo ""
echo "Base de datos: Tasks"
echo "Tablas: 7 (users, tasks, roles, permissions, user_roles, role_permissions, alembic_version)"
echo ""
echo "Usuarios creados:"
echo "  - admin@example.com / Admin123! (Admin)"
echo "  - manager@example.com / Manager123! (Manager)"
echo "  - developer@example.com / Developer123! (Member)"
echo "  - tester@example.com / Tester123! (Member)"
echo ""
echo "Tareas de ejemplo: 15"
echo ""
echo "Puedes iniciar la aplicación con:"
echo "  uvicorn app.main:app --reload"
echo ""
