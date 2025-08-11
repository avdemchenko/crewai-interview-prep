"""
Session service for managing interview sessions and user data.
"""

import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from ..models.database import (
    InterviewSessionDB, 
    QuestionDB, 
    AnswerDB, 
    FeedbackDB,
    SessionStatus,
    QuestionCategory
)
from ..models.schemas import (
    InterviewSessionCreate,
    InterviewSessionResponse,
    SessionProgressResponse,
    UserAnalyticsResponse,
    QuestionResponse,
    AnswerResponse,
    FeedbackResponse
)
from ..config import settings


class SessionService:
    """Service for managing interview sessions and related operations."""
    
    async def create_session(
        self,
        db: AsyncSession,
        session_data: InterviewSessionCreate
    ) -> InterviewSessionResponse:
        """Create a new interview session."""
        
        session = InterviewSessionDB(
            id=str(uuid.uuid4()),
            user_id=session_data.user_id,
            position=session_data.position,
            company=session_data.company,
            status=SessionStatus.CREATED,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.add(session)
        await db.commit()
        await db.refresh(session)
        
        return InterviewSessionResponse.from_orm(session)
    
    async def get_session(
        self,
        db: AsyncSession,
        session_id: str
    ) -> Optional[InterviewSessionResponse]:
        """Get a session by ID."""
        
        result = await db.execute(
            select(InterviewSessionDB)
            .where(InterviewSessionDB.id == session_id)
        )
        session = result.scalar_one_or_none()
        
        if session:
            return InterviewSessionResponse.from_orm(session)
        return None
    
    async def get_user_sessions(
        self,
        db: AsyncSession,
        user_id: str,
        limit: int = 50,
        offset: int = 0
    ) -> List[InterviewSessionResponse]:
        """Get all sessions for a user."""
        
        result = await db.execute(
            select(InterviewSessionDB)
            .where(InterviewSessionDB.user_id == user_id)
            .order_by(InterviewSessionDB.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        
        sessions = result.scalars().all()
        return [InterviewSessionResponse.from_orm(session) for session in sessions]
    
    async def update_session_status(
        self,
        db: AsyncSession,
        session_id: str,
        status: SessionStatus
    ) -> Optional[InterviewSessionResponse]:
        """Update session status."""
        
        result = await db.execute(
            select(InterviewSessionDB)
            .where(InterviewSessionDB.id == session_id)
        )
        session = result.scalar_one_or_none()
        
        if session:
            session.status = status
            session.updated_at = datetime.utcnow()
            await db.commit()
            await db.refresh(session)
            return InterviewSessionResponse.from_orm(session)
        
        return None
    
    async def delete_session(
        self,
        db: AsyncSession,
        session_id: str,
        user_id: str
    ) -> bool:
        """Delete a session (only if it belongs to the user)."""
        
        result = await db.execute(
            select(InterviewSessionDB)
            .where(
                and_(
                    InterviewSessionDB.id == session_id,
                    InterviewSessionDB.user_id == user_id
                )
            )
        )
        session = result.scalar_one_or_none()
        
        if session:
            await db.delete(session)
            await db.commit()
            return True
        
        return False
    
    async def get_session_progress(
        self,
        db: AsyncSession,
        session_id: str
    ) -> Optional[SessionProgressResponse]:
        """Get progress information for a session."""
        
        # Get session
        session_result = await db.execute(
            select(InterviewSessionDB)
            .where(InterviewSessionDB.id == session_id)
        )
        session = session_result.scalar_one_or_none()
        
        if not session:
            return None
        
        # Get question count
        total_questions_result = await db.execute(
            select(func.count(QuestionDB.id))
            .where(QuestionDB.session_id == session_id)
        )
        total_questions = total_questions_result.scalar() or 0
        
        # Get answered questions count
        answered_questions_result = await db.execute(
            select(func.count(AnswerDB.id))
            .join(QuestionDB)
            .where(QuestionDB.session_id == session_id)
        )
        answered_questions = answered_questions_result.scalar() or 0
        
        # Get current question (if any)
        current_question = None
        if total_questions > answered_questions:
            current_question_result = await db.execute(
                select(QuestionDB)
                .where(QuestionDB.session_id == session_id)
                .outerjoin(AnswerDB)
                .where(AnswerDB.id.is_(None))
                .order_by(QuestionDB.order_index)
                .limit(1)
            )
            current_question_db = current_question_result.scalar_one_or_none()
            if current_question_db:
                current_question = QuestionResponse.from_orm(current_question_db)
        
        # Get average score
        avg_score_result = await db.execute(
            select(func.avg(FeedbackDB.score))
            .join(AnswerDB)
            .join(QuestionDB)
            .where(QuestionDB.session_id == session_id)
        )
        average_score = avg_score_result.scalar()
        
        return SessionProgressResponse(
            session_id=session_id,
            total_questions=total_questions,
            answered_questions=answered_questions,
            current_question=current_question,
            average_score=average_score,
            status=session.status
        )
    
    async def get_user_analytics(
        self,
        db: AsyncSession,
        user_id: str
    ) -> UserAnalyticsResponse:
        """Get analytics for a user across all sessions."""
        
        # Get total sessions
        total_sessions_result = await db.execute(
            select(func.count(InterviewSessionDB.id))
            .where(InterviewSessionDB.user_id == user_id)
        )
        total_sessions = total_sessions_result.scalar() or 0
        
        # Get completed sessions
        completed_sessions_result = await db.execute(
            select(func.count(InterviewSessionDB.id))
            .where(
                and_(
                    InterviewSessionDB.user_id == user_id,
                    InterviewSessionDB.status == SessionStatus.COMPLETED
                )
            )
        )
        completed_sessions = completed_sessions_result.scalar() or 0
        
        # Get average score across all sessions
        avg_score_result = await db.execute(
            select(func.avg(FeedbackDB.score))
            .join(AnswerDB)
            .join(QuestionDB)
            .join(InterviewSessionDB)
            .where(InterviewSessionDB.user_id == user_id)
        )
        average_score = avg_score_result.scalar() or 0.0
        
        # Get performance by category
        category_scores = {}
        for category in QuestionCategory:
            category_score_result = await db.execute(
                select(func.avg(FeedbackDB.score))
                .join(AnswerDB)
                .join(QuestionDB)
                .join(InterviewSessionDB)
                .where(
                    and_(
                        InterviewSessionDB.user_id == user_id,
                        QuestionDB.category == category
                    )
                )
            )
            score = category_score_result.scalar()
            if score is not None:
                category_scores[category] = score
        
        # Find strongest and weakest categories
        strongest_category = None
        weakest_category = None
        if category_scores:
            strongest_category = max(category_scores.keys(), key=lambda k: category_scores[k])
            weakest_category = min(category_scores.keys(), key=lambda k: category_scores[k])
        
        # Generate improvement suggestions
        improvement_suggestions = []
        if weakest_category and category_scores.get(weakest_category, 0) < 6.0:
            improvement_suggestions.append(f"Focus on improving {weakest_category.value} skills")
        
        if average_score < 7.0:
            improvement_suggestions.extend([
                "Practice providing more specific examples in your responses",
                "Work on structuring your answers with clear problem-solution-impact format"
            ])
        
        if completed_sessions < 3:
            improvement_suggestions.append("Complete more practice sessions to build confidence")
        
        return UserAnalyticsResponse(
            user_id=user_id,
            total_sessions=total_sessions,
            completed_sessions=completed_sessions,
            average_score=round(average_score, 2),
            strongest_category=strongest_category,
            weakest_category=weakest_category,
            improvement_suggestions=improvement_suggestions
        )
    
    async def get_session_questions_and_answers(
        self,
        db: AsyncSession,
        session_id: str
    ) -> List[Dict[str, Any]]:
        """Get all questions and answers for a session."""
        
        result = await db.execute(
            select(QuestionDB, AnswerDB, FeedbackDB)
            .outerjoin(AnswerDB, QuestionDB.id == AnswerDB.question_id)
            .outerjoin(FeedbackDB, AnswerDB.id == FeedbackDB.answer_id)
            .where(QuestionDB.session_id == session_id)
            .order_by(QuestionDB.order_index)
        )
        
        questions_data = []
        for question, answer, feedback in result.fetchall():
            question_data = {
                "question": QuestionResponse.from_orm(question),
                "answer": AnswerResponse.from_orm(answer) if answer else None,
                "feedback": FeedbackResponse.from_orm(feedback) if feedback else None
            }
            questions_data.append(question_data)
        
        return questions_data
    
    async def is_session_expired(
        self,
        db: AsyncSession,
        session_id: str
    ) -> bool:
        """Check if a session has expired."""
        
        result = await db.execute(
            select(InterviewSessionDB.updated_at)
            .where(InterviewSessionDB.id == session_id)
        )
        last_updated = result.scalar_one_or_none()
        
        if not last_updated:
            return True
        
        expiry_time = last_updated + timedelta(minutes=settings.session_timeout_minutes)
        return datetime.utcnow() > expiry_time
    
    async def cleanup_expired_sessions(self, db: AsyncSession) -> int:
        """Clean up expired sessions."""
        
        expiry_cutoff = datetime.utcnow() - timedelta(minutes=settings.session_timeout_minutes)
        
        result = await db.execute(
            select(InterviewSessionDB)
            .where(
                and_(
                    InterviewSessionDB.updated_at < expiry_cutoff,
                    InterviewSessionDB.status.in_([SessionStatus.CREATED, SessionStatus.IN_PROGRESS])
                )
            )
        )
        
        expired_sessions = result.scalars().all()
        
        for session in expired_sessions:
            session.status = SessionStatus.CANCELLED
            session.updated_at = datetime.utcnow()
        
        await db.commit()
        return len(expired_sessions)


# Global service instance
_session_service: Optional[SessionService] = None


def get_session_service() -> SessionService:
    """Get the global session service instance."""
    global _session_service
    if _session_service is None:
        _session_service = SessionService()
    return _session_service
