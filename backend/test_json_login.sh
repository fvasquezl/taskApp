#!/bin/bash
# Test JSON Login Endpoint

echo "=================================="
echo "Testing JSON Login Endpoint"
echo "=================================="
echo ""

# Test 1: Login with JSON (Admin)
echo "1. Login with JSON (Admin)..."
curl -s -X POST "http://localhost:8000/api/v1/auth/login-json" \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "Admin123!"}'
echo -e "\n\n"

# Test 2: Login with JSON (Manager)
echo "2. Login with JSON (Manager)..."
curl -s -X POST "http://localhost:8000/api/v1/auth/login-json" \
  -H "Content-Type: application/json" \
  -d '{"email": "manager@example.com", "password": "Manager123!"}'
echo -e "\n\n"

# Test 3: Invalid credentials
echo "3. Test invalid credentials..."
curl -s -X POST "http://localhost:8000/api/v1/auth/login-json" \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "WrongPassword"}'
echo -e "\n\n"

echo "=================================="
echo "Tests Completed!"
echo "=================================="
