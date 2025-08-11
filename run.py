#!/usr/bin/env python3
"""
Simple startup script for the FastAPI Interview Preparation System.
"""

import uvicorn
from app.config import settings

if __name__ == "__main__":
    print("🚀 Starting FastAPI Interview Preparation System")
    print(f"📍 Server will be available at: http://localhost:8000")
    print(f"📚 API Documentation: http://localhost:8000/docs")
    print(f"🔧 Debug Mode: {settings.debug}")
    print("=" * 50)
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level="debug" if settings.debug else "info"
    )
