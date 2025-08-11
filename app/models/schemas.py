"""
Pydantic schemas for request/response validation.
"""

import json
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, validator
from enum import Enum

from .database import SessionStatus, QuestionCategory


# Request/Response Models
class InterviewSessionCreate(BaseModel):
    """Schema for creating a new interview session."""
    user_id: str = Field(..., description="User identifier")
    position: str = Field(default="Forward Deployed AI Engineer", description="Position being interviewed for")
    company: str = Field(default="Palantir", description="Company name")


class InterviewSessionResponse(BaseModel):
    """Schema for interview session response."""
    id: str
    user_id: str
    position: str
    company: str
    status: SessionStatus
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class QuestionResponse(BaseModel):
    """Schema for question response."""
    id: str
    session_id: str
    category: QuestionCategory
    question_text: str
    asked_at: datetime
    order_index: int
    
    class Config:
        from_attributes = True


class AnswerCreate(BaseModel):
    """Schema for creating an answer."""
    question_id: str = Field(..., description="Question ID being answered")
    answer_text: str = Field(..., min_length=1, description="Answer content")


class AnswerResponse(BaseModel):
    """Schema for answer response."""
    id: str
    question_id: str
    answer_text: str
    submitted_at: datetime
    
    class Config:
        from_attributes = True


class FeedbackResponse(BaseModel):
    """Schema for feedback response."""
    id: str
    answer_id: str
    strengths: List[str]
    improvements: List[str]
    next_level_tips: List[str]
    score: float = Field(..., ge=0.0, le=10.0, description="Score from 0-10")
    detailed_analysis: str
    created_at: datetime
    
    @validator('strengths', 'improvements', 'next_level_tips', pre=True)
    def parse_json_lists(cls, v):
        """Parse JSON strings to lists."""
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return []
        return v if v else []
    
    class Config:
        from_attributes = True


class InterviewStartRequest(BaseModel):
    """Schema for starting an interview."""
    session_id: str = Field(..., description="Interview session ID")
    categories: Optional[List[QuestionCategory]] = Field(
        default=None, 
        description="Specific categories to focus on (optional)"
    )


class InterviewAnswerRequest(BaseModel):
    """Schema for submitting an interview answer."""
    session_id: str = Field(..., description="Interview session ID")
    answer_text: str = Field(..., min_length=1, description="Answer content")


class InterviewNextRequest(BaseModel):
    """Schema for requesting next question."""
    session_id: str = Field(..., description="Interview session ID")


class SessionProgressResponse(BaseModel):
    """Schema for session progress."""
    session_id: str
    total_questions: int
    answered_questions: int
    current_question: Optional[QuestionResponse]
    average_score: Optional[float]
    status: SessionStatus


class UserAnalyticsResponse(BaseModel):
    """Schema for user analytics."""
    user_id: str
    total_sessions: int
    completed_sessions: int
    average_score: float
    strongest_category: Optional[QuestionCategory]
    weakest_category: Optional[QuestionCategory]
    improvement_suggestions: List[str]


class SessionExportRequest(BaseModel):
    """Schema for session export request."""
    session_id: str = Field(..., description="Session ID to export")
    include_feedback: bool = Field(default=True, description="Include detailed feedback")
    format: str = Field(default="json", pattern="^(json|pdf)$", description="Export format")


# WebSocket Message Schemas
class WebSocketMessage(BaseModel):
    """Base WebSocket message schema."""
    type: str
    data: dict


class InterviewMessage(WebSocketMessage):
    """Interview-specific WebSocket message."""
    session_id: str


# Error Response Schemas
class ErrorResponse(BaseModel):
    """Standard error response schema."""
    error: str
    detail: Optional[str] = None
    code: Optional[str] = None


class ValidationErrorResponse(BaseModel):
    """Validation error response schema."""
    error: str = "Validation Error"
    details: List[dict]


# Convenience aliases
InterviewSession = InterviewSessionResponse
Question = QuestionResponse  
Answer = AnswerResponse
Feedback = FeedbackResponse
