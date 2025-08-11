"""
FastAPI Interview Preparation System with CrewAI
Main application entry point with comprehensive error handling and logging.
"""

import logging
import traceback
from contextlib import asynccontextmanager
from typing import Dict, Any
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import uvicorn

from .config import settings
from .models import init_db
from .api import interview_router, feedback_router
from .websocket import websocket_endpoint
from .models.schemas import ErrorResponse, ValidationErrorResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("interview_prep.log") if not settings.debug else logging.NullHandler()
    ]
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting FastAPI Interview Preparation System")
    
    try:
        # Initialize database
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down FastAPI Interview Preparation System")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="""
    A comprehensive FastAPI application for AI-powered interview preparation using CrewAI framework.
    
    ## Features
    
    * **AI-Powered Interviews**: Realistic interview experience with Jackson Lamb (Senior Hiring Manager)
    * **Intelligent Feedback**: Detailed analysis and coaching from AI Coach
    * **Multi-Category Questions**: Technical, Problem-solving, Customer Interaction, Leadership, and Palantir-specific
    * **Real-time Communication**: WebSocket support for interactive sessions
    * **Progress Tracking**: Comprehensive analytics and performance metrics
    * **Session Management**: Create, manage, and export interview sessions
    
    ## Target Role
    
    Palantir Forward Deployed AI Engineer - combining deep technical AI/ML expertise with client-facing skills.
    """,
    debug=settings.debug,
    lifespan=lifespan
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "*.localhost"]
)


# Custom exception handlers
@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: HTTPException):
    """Custom HTTP exception handler with logging."""
    logger.warning(
        f"HTTP {exc.status_code} error on {request.method} {request.url}: {exc.detail}"
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=f"HTTP {exc.status_code}",
            detail=exc.detail,
            code=str(exc.status_code)
        ).dict()
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Custom validation exception handler."""
    logger.warning(f"Validation error on {request.method} {request.url}: {exc.errors()}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ValidationErrorResponse(
            details=[
                {
                    "field": ".".join(str(loc) for loc in error["loc"]),
                    "message": error["msg"],
                    "type": error["type"]
                }
                for error in exc.errors()
            ]
        ).dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """General exception handler for unexpected errors."""
    logger.error(
        f"Unexpected error on {request.method} {request.url}: {str(exc)}\n"
        f"Traceback: {traceback.format_exc()}"
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            error="Internal Server Error",
            detail="An unexpected error occurred. Please try again later." if not settings.debug else str(exc),
            code="INTERNAL_ERROR"
        ).dict()
    )


# Middleware for request logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests for debugging and monitoring."""
    import time
    start_time = time.time()
    
    # Log request
    logger.info(f"Request: {request.method} {request.url}")
    
    # Process request
    response = await call_next(request)
    
    # Log response
    process_time = time.time() - start_time
    logger.info(
        f"Response: {response.status_code} for {request.method} {request.url} "
        f"(processed in {process_time:.3f}s)"
    )
    
    return response


# Include routers
app.include_router(interview_router)
app.include_router(feedback_router)

# WebSocket endpoint
app.websocket("/ws/interview/{session_id}")(websocket_endpoint)


# Health check endpoints
@app.get("/", tags=["health"])
async def root():
    """Root endpoint with basic information."""
    return {
        "message": "FastAPI Interview Preparation System",
        "version": settings.version,
        "status": "healthy",
        "features": [
            "AI-Powered Interviews",
            "Intelligent Feedback", 
            "Real-time Communication",
            "Progress Tracking",
            "Session Management"
        ]
    }


@app.get("/health", tags=["health"])
async def health_check():
    """Health check endpoint."""
    import time
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": settings.version
    }


@app.get("/info", tags=["health"])
async def app_info():
    """Application information endpoint."""
    return {
        "app_name": settings.app_name,
        "version": settings.version,
        "debug": settings.debug,
        "database_url": settings.database_url.split("://")[0] + "://***",  # Hide credentials
        "features": {
            "websockets": True,
            "crewai_agents": True,
            "session_management": True,
            "feedback_system": True,
            "analytics": True,
            "export": True
        },
        "supported_formats": ["json"],
        "question_categories": [
            "technical",
            "problem_solving", 
            "customer_interaction",
            "leadership",
            "palantir_specific"
        ]
    }


# Development server runner
if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level="debug" if settings.debug else "info"
    )
