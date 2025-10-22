"""
FastAPI Task Management System - Main Application Entry Point

This is the main module that initializes the FastAPI application.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings

# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="A task management API with role-based access control, following JSON:API specification",
    version="1.0.0",
    debug=settings.DEBUG,
    docs_url="/docs",  # Swagger UI
    redoc_url="/redoc",  # ReDoc
)

# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
    max_age=3600,
)


# Security headers middleware
@app.middleware("http")
async def add_security_headers(request, call_next):
    """Add security headers to all responses."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    if not settings.DEBUG:
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
    return response


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint to verify API is running.

    Returns:
        JSON response with status and application info
    """
    return JSONResponse(
        status_code=200,
        content={
            "status": "healthy",
            "app": settings.APP_NAME,
            "environment": settings.ENVIRONMENT,
            "debug": settings.DEBUG,
        },
    )


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint with API information.

    Returns:
        JSON response with API welcome message and documentation links
    """
    return {
        "message": "Welcome to the Task Management API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
        "api": "/api/v1",
    }


# API Routes - Mount routers
from app.api.v1 import auth, examples, roles, tasks, users

# Authentication routes
app.include_router(auth.router, prefix="/api/v1", tags=["Authentication"])

# Role management routes (Sprint 3)
app.include_router(roles.router, prefix="/api/v1", tags=["Roles"])

# User management routes (Sprint 3)
app.include_router(users.router, prefix="/api/v1", tags=["Users"])

# Task management routes (Sprint 4)
app.include_router(tasks.router, prefix="/api/v1/tasks", tags=["Tasks"])

# Authorization examples (Sprint 3)
app.include_router(examples.router, prefix="/api/v1", tags=["Examples"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
