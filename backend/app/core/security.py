"""
Security utilities for password hashing and JWT token management.

This module provides:
- Password hashing with bcrypt (cost factor 12)
- Password verification with constant-time comparison
- JWT token creation with user claims and permissions
- JWT token verification and decoding
- Password strength validation
"""

import re
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from fastapi import HTTPException, status
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

# Password hashing context
# bcrypt with cost factor 12 (default) - balance between security and performance
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt with cost factor 12.

    Args:
        password: Plain text password to hash

    Returns:
        str: Bcrypt hashed password

    Example:
        >>> hashed = hash_password("SecurePass123!")
        >>> len(hashed)
        60

    Security Notes:
        - Uses bcrypt algorithm (OWASP recommended)
        - Cost factor 12 provides strong security
        - Automatically salted
        - Constant-time comparison via verify_password()
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain password against a hashed password.

    Uses constant-time comparison to prevent timing attacks.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Bcrypt hashed password from database

    Returns:
        bool: True if password matches, False otherwise

    Example:
        >>> hashed = hash_password("SecurePass123!")
        >>> verify_password("SecurePass123!", hashed)
        True
        >>> verify_password("WrongPassword", hashed)
        False

    Security Notes:
        - Uses constant-time comparison (timing attack resistant)
        - Never log passwords in production
        - Returns False for any verification errors
    """
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        # Return False for any verification errors
        # This prevents information leakage
        return False


def validate_password_strength(password: str) -> bool:
    """
    Validate password meets strength requirements.

    Password Requirements:
        - Minimum 8 characters
        - At least one uppercase letter (A-Z)
        - At least one lowercase letter (a-z)
        - At least one digit (0-9)
        - At least one special character (!@#$%^&*()_+-=[]{}|;:,.<>?)

    Args:
        password: Plain text password to validate

    Returns:
        bool: True if password is strong enough

    Raises:
        ValueError: If password doesn't meet requirements (with specific message)

    Example:
        >>> validate_password_strength("SecurePass123!")
        True
        >>> validate_password_strength("weak")
        ValueError: Password must be at least 8 characters long
    """
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")

    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must contain at least one uppercase letter")

    if not re.search(r"[a-z]", password):
        raise ValueError("Password must contain at least one lowercase letter")

    if not re.search(r"\d", password):
        raise ValueError("Password must contain at least one digit")

    if not re.search(r"[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]", password):
        raise ValueError("Password must contain at least one special character")

    return True


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token with user data and permissions.

    Token Claims:
        - sub: User ID (subject)
        - email: User email address
        - name: User full name
        - permissions: List of permission names (flattened from roles)
        - exp: Expiration timestamp (Unix timestamp)
        - iat: Issued at timestamp (Unix timestamp)
        - type: Token type ("access")

    Args:
        data: Dictionary with user data (must include: user_id, email, name, permissions)
        expires_delta: Optional expiration time delta. Defaults to ACCESS_TOKEN_EXPIRE_MINUTES

    Returns:
        str: Encoded JWT token

    Example:
        >>> token_data = {
        ...     "user_id": 1,
        ...     "email": "user@example.com",
        ...     "name": "John Doe",
        ...     "permissions": ["create_tasks", "assign_tasks"]
        ... }
        >>> token = create_access_token(token_data)
        >>> len(token) > 100  # JWT tokens are long strings
        True

    Security Notes:
        - Token signed with SECRET_KEY (HS256 algorithm)
        - Default expiration: 1 hour (configurable)
        - Include only necessary claims (no sensitive data)
        - Never include password or password hash
    """
    to_encode = data.copy()

    # Set expiration time
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )

    # Build JWT claims
    to_encode.update(
        {
            "sub": str(data.get("user_id")),  # Subject (user ID)
            "email": data.get("email"),
            "name": data.get("name"),
            "permissions": data.get("permissions", []),
            "exp": expire,  # Expiration time
            "iat": datetime.utcnow(),  # Issued at
            "type": "access",  # Token type
        }
    )

    # Encode JWT
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )

    return encoded_jwt


def verify_token(token: str) -> Dict[str, Any]:
    """
    Verify and decode a JWT token.

    Args:
        token: JWT token string to verify

    Returns:
        dict: Decoded token payload with claims

    Raises:
        HTTPException: 401 if token is invalid, expired, or malformed

    Example:
        >>> token = create_access_token({
        ...     "user_id": 1,
        ...     "email": "user@example.com",
        ...     "name": "John Doe",
        ...     "permissions": ["create_tasks"]
        ... })
        >>> payload = verify_token(token)
        >>> payload["sub"]
        '1'
        >>> payload["email"]
        'user@example.com'

    Security Notes:
        - Verifies signature with SECRET_KEY
        - Checks expiration automatically
        - Returns 401 Unauthorized for any validation failure
        - Use in get_current_user dependency
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # Decode and verify JWT
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )

        # Validate required claims
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception

        return payload

    except JWTError:
        raise credentials_exception
