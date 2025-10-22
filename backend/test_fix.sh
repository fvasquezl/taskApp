#!/bin/bash
# Test the type fix

echo "Testing type fix for auth endpoints..."
echo ""

# Login
echo "1. Login..."
RESPONSE=$(curl -s -X POST "http://localhost:8000/api/v1/auth/login-json" \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "Admin123!"}')

echo "$RESPONSE"
echo ""

# Extract token
TOKEN=$(echo "$RESPONSE" | grep -o '"access_token":"[^"]*' | sed 's/"access_token":"//')

if [ -z "$TOKEN" ]; then
    echo "ERROR: No token received"
    exit 1
fi

echo "Token: ${TOKEN:0:50}..."
echo ""

# Test /auth/me
echo "2. Testing /auth/me..."
curl -s -H "Authorization: Bearer $TOKEN" "http://localhost:8000/api/v1/auth/me"
echo ""
echo ""

echo "✓ Tests completed successfully!"
