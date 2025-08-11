"""
Interview API endpoints for session management and interview flow.
"""

import random
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import get_db, SessionStatus, QuestionCategory
from ..models.schemas import (
    InterviewSessionCreate,
    InterviewSessionResponse,
    InterviewStartRequest,
    InterviewAnswerRequest,
    InterviewNextRequest,
    SessionProgressResponse,
    QuestionResponse,
    ErrorResponse
)
from ..services import get_session_service, get_crew_service

router = APIRouter(prefix="/api", tags=["interview"])


@router.post(
    "/sessions/",
    response_model=InterviewSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create new interview session",
    description="Create a new interview session for a user"
)
async def create_session(
    session_data: InterviewSessionCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new interview session."""
    try:
        session_service = get_session_service()
        session = await session_service.create_session(db, session_data)
        return session
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create session: {str(e)}"
        )


@router.get(
    "/sessions/{session_id}",
    response_model=InterviewSessionResponse,
    summary="Get session details",
    description="Get details of a specific interview session"
)
async def get_session(
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get session details."""
    session_service = get_session_service()
    session = await session_service.get_session(db, session_id)
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    return session


@router.get(
    "/sessions/",
    response_model=List[InterviewSessionResponse],
    summary="List user sessions",
    description="Get all sessions for a specific user"
)
async def list_user_sessions(
    user_id: str,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """List all sessions for a user."""
    session_service = get_session_service()
    sessions = await session_service.get_user_sessions(db, user_id, limit, offset)
    return sessions


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete session",
    description="Delete an interview session"
)
async def delete_session(
    session_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete a session."""
    session_service = get_session_service()
    deleted = await session_service.delete_session(db, session_id, user_id)
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found or not authorized to delete"
        )


@router.post(
    "/interview/start",
    response_model=QuestionResponse,
    summary="Start interview session",
    description="Start an interview session and get the first question"
)
async def start_interview(
    request: InterviewStartRequest,
    db: AsyncSession = Depends(get_db)
):
    """Start an interview session."""
    session_service = get_session_service()
    crew_service = get_crew_service()
    
    # Check if session exists and is valid
    session = await session_service.get_session(db, request.session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    # Update session status to in progress
    await session_service.update_session_status(
        db, request.session_id, SessionStatus.IN_PROGRESS
    )
    
    # Determine question category
    if request.categories:
        category = random.choice(request.categories)
    else:
        # Default mix of categories for comprehensive interview
        category = random.choice(list(QuestionCategory))
    
    try:
        # Generate first question
        question_data = await crew_service.generate_question(
            session_id=request.session_id,
            category=category,
            previous_questions=[],
            difficulty_level="intermediate"
        )
        
        # Save question to database
        question_db = await crew_service.save_question_to_db(
            db=db,
            session_id=request.session_id,
            question_data=question_data,
            order_index=1
        )
        
        return QuestionResponse.from_orm(question_db)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start interview: {str(e)}"
        )


@router.post(
    "/interview/answer",
    response_model=dict,
    summary="Submit answer",
    description="Submit an answer to the current question and get feedback"
)
async def submit_answer(
    request: InterviewAnswerRequest,
    db: AsyncSession = Depends(get_db)
):
    """Submit an answer to the current question."""
    session_service = get_session_service()
    crew_service = get_crew_service()
    
    # Get session progress to find current question
    progress = await session_service.get_session_progress(db, request.session_id)
    if not progress or not progress.current_question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No current question found for this session"
        )
    
    current_question = progress.current_question
    
    try:
        # Save answer to database
        answer_db = await crew_service.save_answer_to_db(
            db=db,
            question_id=current_question.id,
            answer_text=request.answer_text
        )
        
        # Generate feedback
        feedback_data = await crew_service.analyze_answer(
            question=current_question.question_text,
            answer=request.answer_text,
            category=current_question.category
        )
        
        # Save feedback to database
        feedback_db = await crew_service.save_feedback_to_db(
            db=db,
            answer_id=answer_db.id,
            feedback_data=feedback_data
        )
        
        return {
            "message": "Answer submitted successfully",
            "answer_id": answer_db.id,
            "feedback_id": feedback_db.id,
            "feedback": {
                "strengths": feedback_data["strengths"],
                "improvements": feedback_data["improvements"],
                "next_level_tips": feedback_data["next_level_tips"],
                "score": feedback_data["score"],
                "detailed_analysis": feedback_data["detailed_analysis"]
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit answer: {str(e)}"
        )


@router.get(
    "/interview/question",
    response_model=QuestionResponse,
    summary="Get current question",
    description="Get the current question for an interview session"
)
async def get_current_question(
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get the current question for a session."""
    session_service = get_session_service()
    
    progress = await session_service.get_session_progress(db, session_id)
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    if not progress.current_question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No current question found"
        )
    
    return progress.current_question


@router.post(
    "/interview/next",
    response_model=QuestionResponse,
    summary="Get next question",
    description="Move to the next question in the interview"
)
async def get_next_question(
    request: InterviewNextRequest,
    db: AsyncSession = Depends(get_db)
):
    """Get the next question in the interview."""
    session_service = get_session_service()
    crew_service = get_crew_service()
    
    # Get current progress
    progress = await session_service.get_session_progress(db, request.session_id)
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    # Check if we've reached the maximum number of questions
    from ..config import settings
    if progress.total_questions >= settings.max_questions_per_session:
        # Mark session as completed
        await session_service.update_session_status(
            db, request.session_id, SessionStatus.COMPLETED
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum number of questions reached. Session completed."
        )
    
    # Get previous questions to avoid repetition
    previous_questions = await crew_service.get_session_questions(db, request.session_id)
    
    # Select next category (rotate through categories for variety)
    categories = list(QuestionCategory)
    next_category_index = progress.total_questions % len(categories)
    category = categories[next_category_index]
    
    try:
        # Generate next question
        question_data = await crew_service.generate_question(
            session_id=request.session_id,
            category=category,
            previous_questions=previous_questions,
            difficulty_level="intermediate"
        )
        
        # Save question to database
        question_db = await crew_service.save_question_to_db(
            db=db,
            session_id=request.session_id,
            question_data=question_data,
            order_index=progress.total_questions + 1
        )
        
        return QuestionResponse.from_orm(question_db)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate next question: {str(e)}"
        )


@router.get(
    "/interview/progress/{session_id}",
    response_model=SessionProgressResponse,
    summary="Get session progress",
    description="Get progress information for an interview session"
)
async def get_session_progress(
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get session progress."""
    session_service = get_session_service()
    
    progress = await session_service.get_session_progress(db, session_id)
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    return progress
