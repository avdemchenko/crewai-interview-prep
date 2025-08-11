"""
Database configuration and models for the interview preparation system.
"""

import asyncio
from datetime import datetime
from typing import AsyncGenerator
from sqlalchemy import Column, String, DateTime, Text, Float, ForeignKey, Integer, Enum
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import enum

from ..config import settings

# Create async engine
engine = create_async_engine(
    settings.database_url.replace("sqlite://", "sqlite+aiosqlite://"),
    echo=settings.debug,
    future=True
)

# Create async session maker
AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

# Base class for all models
Base = declarative_base()


class SessionStatus(enum.Enum):
    """Interview session status enum."""
    CREATED = "created"
    IN_PROGRESS = "in_progress" 
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class QuestionCategory(enum.Enum):
    """Question category enum."""
    TECHNICAL = "technical"
    PROBLEM_SOLVING = "problem_solving"
    CUSTOMER_INTERACTION = "customer_interaction"
    LEADERSHIP = "leadership"
    PALANTIR_SPECIFIC = "palantir_specific"


# Database Models
class InterviewSessionDB(Base):
    """Interview session database model."""
    __tablename__ = "interview_sessions"
    
    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False, index=True)
    position = Column(String, default="Forward Deployed AI Engineer")
    company = Column(String, default="Palantir")
    status = Column(Enum(SessionStatus), default=SessionStatus.CREATED, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    questions = relationship("QuestionDB", back_populates="session", cascade="all, delete-orphan")


class QuestionDB(Base):
    """Question database model."""
    __tablename__ = "questions"
    
    id = Column(String, primary_key=True)
    session_id = Column(String, ForeignKey("interview_sessions.id"), nullable=False, index=True)
    category = Column(Enum(QuestionCategory), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    asked_at = Column(DateTime, default=datetime.utcnow)
    order_index = Column(Integer, nullable=False, default=0)
    
    # Relationships
    session = relationship("InterviewSessionDB", back_populates="questions")
    answers = relationship("AnswerDB", back_populates="question", cascade="all, delete-orphan")


class AnswerDB(Base):
    """Answer database model."""
    __tablename__ = "answers"
    
    id = Column(String, primary_key=True)
    question_id = Column(String, ForeignKey("questions.id"), nullable=False, index=True)
    answer_text = Column(Text, nullable=False)
    submitted_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    question = relationship("QuestionDB", back_populates="answers")
    feedback = relationship("FeedbackDB", back_populates="answer", uselist=False, cascade="all, delete-orphan")


class FeedbackDB(Base):
    """Feedback database model."""
    __tablename__ = "feedback"
    
    id = Column(String, primary_key=True)
    answer_id = Column(String, ForeignKey("answers.id"), nullable=False, unique=True, index=True)
    strengths = Column(Text)  # JSON string
    improvements = Column(Text)  # JSON string  
    next_level_tips = Column(Text)  # JSON string
    score = Column(Float, nullable=False)
    detailed_analysis = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    answer = relationship("AnswerDB", back_populates="feedback")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Get database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db() -> None:
    """Initialize database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
