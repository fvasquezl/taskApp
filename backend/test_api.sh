#!/bin/bash
# Quick API Test Script

echo "==================================="
echo "Testing FastAPI Task Management API"
echo "==================================="
echo ""

# Test 1: Health Check
echo "1. Testing Health Endpoint..."
curl -s http://localhost:8000/health
echo -e "\n"

# Test 2: Login
echo "2. Testing Login..."
RESPONSE=$(curl -s -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@example.com&password=Admin123!")

echo "$RESPONSE"
echo -e "\n"

# Extract token (using grep and sed for compatibility)
TOKEN=$(echo "$RESPONSE" | grep -o '"access_token":"[^"]*' | sed 's/"access_token":"//')

if [ -z "$TOKEN" ]; then
    echo "ERROR: Failed to get token"
    exit 1
fi

echo "Token obtained: ${TOKEN:0:50}..."
echo -e "\n"

# Test 3: Get Current User
echo "3. Testing /auth/me endpoint..."
curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/auth/me
echo -e "\n\n"

# Test 4: List Tasks
echo "4. Testing GET /tasks endpoint..."
curl -s -H "Authorization: Bearer $TOKEN" "http://localhost:8000/api/v1/tasks"
echo -e "\n\n"

echo "==================================="
echo "API Tests Completed!"
echo "==================================="
