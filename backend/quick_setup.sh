#!/bin/bash
# Quick Setup Script for Task Management API
# This script helps you set up the database and run the application

echo "========================================="
echo "Task Management API - Quick Setup"
echo "========================================="
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Step 1: Create database
echo -e "${YELLOW}Step 1: Creating MariaDB database...${NC}"
echo "Please enter your MariaDB root password when prompted:"
sudo mariadb <<EOF
CREATE DATABASE IF NOT EXISTS Tasks CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
-- For development, set root password for easier access
-- Uncomment next line and set your password if needed:
-- ALTER USER 'root'@'localhost' IDENTIFIED WITH mysql_native_password BY 'password';
FLUSH PRIVILEGES;
SHOW DATABASES LIKE 'Tasks';
EOF

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Database created successfully${NC}"
else
    echo -e "${RED}✗ Failed to create database${NC}"
    exit 1
fi

echo ""
echo -e "${YELLOW}Step 2: Activating virtual environment...${NC}"
source .venv/bin/activate

echo ""
echo -e "${YELLOW}Step 3: Running database migrations...${NC}"
cd /home/fvasquez/Code/FastApi/tasks

# Create initial migration if it doesn't exist
if [ ! -d "alembic/versions" ] || [ -z "$(ls -A alembic/versions)" ]; then
    echo "Creating initial migration..."
    alembic revision --autogenerate -m "Initial schema"
fi

# Run migrations
alembic upgrade head

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Migrations completed successfully${NC}"
else
    echo -e "${RED}✗ Failed to run migrations${NC}"
    exit 1
fi

echo ""
echo -e "${YELLOW}Step 4: Seeding initial data...${NC}"
python app/seed_data.py

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Data seeded successfully${NC}"
else
    echo -e "${RED}✗ Failed to seed data${NC}"
    exit 1
fi

echo ""
echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}Setup completed successfully!${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""
echo "You can now start the application with:"
echo -e "${YELLOW}uvicorn app.main:app --reload${NC}"
echo ""
echo "Default admin credentials:"
echo "  Email: admin@example.com"
echo "  Password: Admin123!"
echo ""
echo "API Documentation:"
echo "  - Swagger UI: http://localhost:8000/docs"
echo "  - ReDoc: http://localhost:8000/redoc"
echo ""
