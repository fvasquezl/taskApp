# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a FastAPI application with a minimal structure. The entire application is currently contained in `main.py`.

## Development Setup

The project uses a Python virtual environment located at `.venv/`. Dependencies are listed in `requirements.txt` (currently empty, but FastAPI should be installed).

### Running the Application

```bash
# Activate virtual environment (if not already active)
source .venv/bin/activate  # On Linux/Mac
# .venv\Scripts\activate   # On Windows

# Run the development server
uvicorn main:app --reload
```

The `--reload` flag enables auto-reload on code changes for development.

### Testing Endpoints

The application currently has two endpoints:
- `GET /` - Returns a simple "Hello World" response
- `GET /items/{item_id}` - Returns item data with optional query parameter `q`

Test using:
```bash
# Root endpoint
curl http://localhost:8000/

# Items endpoint
curl http://localhost:8000/items/42?q=test
```

## Architecture

**Single-file application**: All routes and application logic are in `main.py`. The FastAPI app instance is named `app`.

When adding new features, consider:
- Keeping the simple structure for small additions
- Splitting into modules (e.g., `routers/`, `models/`, `services/`) as complexity grows
- Following FastAPI conventions for route handlers, dependency injection, and request/response models
