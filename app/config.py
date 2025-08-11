"""
Configuration settings for the FastAPI Interview Preparation System.
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API Configuration
    app_name: str = "FastAPI Interview Preparation System"
    version: str = "1.0.0"
    debug: bool = False
    secret_key: str = "fallback-secret-key-change-in-production"
    
    # OpenAI Configuration
    openai_api_key: str = ""
    
    # Database Configuration
    database_url: str = "sqlite:///./interview_sessions.db"
    
    # CORS Configuration
    allowed_origins: list[str] = ["http://localhost:3000", "http://localhost:8000"]
    
    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_period: int = 3600  # 1 hour
    
    # Session Configuration
    session_timeout_minutes: int = 60
    max_questions_per_session: int = 20
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings."""
    return settings
