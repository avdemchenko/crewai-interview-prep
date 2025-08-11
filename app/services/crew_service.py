"""
CrewAI service for managing interview agents and tasks.
"""

import asyncio
import json
import uuid
from typing import Dict, List, Any, Optional
from datetime import datetime

from crewai import Crew, Process
from sqlalchemy.ext.asyncio import AsyncSession

from ..agents import create_interviewer_agent, create_coach_agent
from ..models.database import QuestionDB, AnswerDB, FeedbackDB
from ..models.schemas import QuestionCategory, FeedbackResponse
from ..config import settings


class CrewService:
    """Service for managing CrewAI agents and orchestrating interview processes."""
    
    def __init__(self):
        self.interviewer_agent = create_interviewer_agent()
        self.coach_agent = create_coach_agent()
        self.active_crews: Dict[str, Crew] = {}
    
    async def generate_question(
        self,
        session_id: str,
        category: QuestionCategory,
        previous_questions: List[str] = None,
        candidate_background: str = None,
        difficulty_level: str = "intermediate"
    ) -> Dict[str, Any]:
        """Generate a new interview question."""
        
        try:
            # Use the interviewer agent to generate a question
            result = self.interviewer_agent.generate_question(
                category=category,
                previous_questions=previous_questions or [],
                candidate_background=candidate_background,
                difficulty_level=difficulty_level
            )
            
            return {
                "question_text": result["question"],
                "category": category,
                "metadata": {
                    "follow_up_suggested": result.get("follow_up_suggested", False),
                    "difficulty_level": difficulty_level,
                    "generated_at": datetime.utcnow().isoformat()
                }
            }
            
        except Exception as e:
            # Fallback question if agent fails
            fallback_questions = {
                QuestionCategory.TECHNICAL: "Tell me about a challenging technical problem you've solved involving AI or machine learning.",
                QuestionCategory.PROBLEM_SOLVING: "Describe a complex problem you've had to break down and solve systematically.",
                QuestionCategory.CUSTOMER_INTERACTION: "Tell me about a time you had to explain a technical concept to a non-technical audience.",
                QuestionCategory.LEADERSHIP: "Describe a situation where you had to lead a team through a difficult project.",
                QuestionCategory.PALANTIR_SPECIFIC: "What interests you about working directly with clients in a forward deployed role?"
            }
            
            return {
                "question_text": fallback_questions.get(category, "Tell me about your experience with AI and machine learning."),
                "category": category,
                "metadata": {
                    "fallback_used": True,
                    "error": str(e),
                    "generated_at": datetime.utcnow().isoformat()
                }
            }
    
    async def analyze_answer(
        self,
        question: str,
        answer: str,
        category: QuestionCategory,
        position: str = "Forward Deployed AI Engineer"
    ) -> Dict[str, Any]:
        """Analyze a candidate's answer and provide feedback."""
        
        try:
            # Use the coach agent to analyze the answer
            result = self.coach_agent.analyze_answer(
                question=question,
                answer=answer,
                category=category,
                position=position
            )
            
            return {
                "strengths": result["strengths"],
                "improvements": result["improvements"], 
                "next_level_tips": result["next_level_tips"],
                "score": result["score"],
                "detailed_analysis": result["detailed_analysis"],
                "analysis_metadata": {
                    "analyzed_at": datetime.utcnow().isoformat(),
                    "category": category.value,
                    "position": position
                }
            }
            
        except Exception as e:
            # Fallback analysis if agent fails
            return {
                "strengths": ["Provided a response to the question"],
                "improvements": ["Consider providing more specific examples", "Add more technical detail"],
                "next_level_tips": ["Connect your experience to business impact", "Discuss lessons learned"],
                "score": 5.0,
                "detailed_analysis": f"Basic analysis completed. Original error: {str(e)}",
                "analysis_metadata": {
                    "analyzed_at": datetime.utcnow().isoformat(),
                    "category": category.value,
                    "position": position,
                    "fallback_used": True
                }
            }
    
    async def create_interview_crew(self, session_id: str, session_context: Dict[str, Any]) -> Crew:
        """Create a crew for conducting an interview session."""
        
        # Create interview task
        interview_task = self.interviewer_agent.create_interview_task(session_context)
        
        # Create crew
        crew = Crew(
            agents=[self.interviewer_agent.agent],
            tasks=[interview_task],
            process=Process.sequential,
            verbose=settings.debug
        )
        
        # Store crew for this session
        self.active_crews[session_id] = crew
        
        return crew
    
    async def create_feedback_crew(self, answer_context: Dict[str, Any]) -> Crew:
        """Create a crew for providing feedback on an answer."""
        
        # Create feedback task
        feedback_task = self.coach_agent.create_feedback_task(answer_context)
        
        # Create crew
        crew = Crew(
            agents=[self.coach_agent.agent],
            tasks=[feedback_task],
            process=Process.sequential,
            verbose=settings.debug
        )
        
        return crew
    
    async def save_question_to_db(
        self,
        db: AsyncSession,
        session_id: str,
        question_data: Dict[str, Any],
        order_index: int
    ) -> QuestionDB:
        """Save a generated question to the database."""
        
        question = QuestionDB(
            id=str(uuid.uuid4()),
            session_id=session_id,
            category=question_data["category"],
            question_text=question_data["question_text"],
            asked_at=datetime.utcnow(),
            order_index=order_index
        )
        
        db.add(question)
        await db.commit()
        await db.refresh(question)
        
        return question
    
    async def save_answer_to_db(
        self,
        db: AsyncSession,
        question_id: str,
        answer_text: str
    ) -> AnswerDB:
        """Save a candidate's answer to the database."""
        
        answer = AnswerDB(
            id=str(uuid.uuid4()),
            question_id=question_id,
            answer_text=answer_text,
            submitted_at=datetime.utcnow()
        )
        
        db.add(answer)
        await db.commit()
        await db.refresh(answer)
        
        return answer
    
    async def save_feedback_to_db(
        self,
        db: AsyncSession,
        answer_id: str,
        feedback_data: Dict[str, Any]
    ) -> FeedbackDB:
        """Save feedback analysis to the database."""
        
        feedback = FeedbackDB(
            id=str(uuid.uuid4()),
            answer_id=answer_id,
            strengths=json.dumps(feedback_data["strengths"]),
            improvements=json.dumps(feedback_data["improvements"]),
            next_level_tips=json.dumps(feedback_data["next_level_tips"]),
            score=feedback_data["score"],
            detailed_analysis=feedback_data["detailed_analysis"],
            created_at=datetime.utcnow()
        )
        
        db.add(feedback)
        await db.commit()
        await db.refresh(feedback)
        
        return feedback
    
    async def get_session_questions(
        self,
        db: AsyncSession,
        session_id: str
    ) -> List[str]:
        """Get all questions asked in a session to avoid repetition."""
        
        from sqlalchemy import select
        
        result = await db.execute(
            select(QuestionDB.question_text)
            .where(QuestionDB.session_id == session_id)
            .order_by(QuestionDB.order_index)
        )
        
        return [row[0] for row in result.fetchall()]
    
    def cleanup_crew(self, session_id: str):
        """Clean up crew resources for a session."""
        if session_id in self.active_crews:
            del self.active_crews[session_id]


# Global service instance
_crew_service: Optional[CrewService] = None


def get_crew_service() -> CrewService:
    """Get the global crew service instance."""
    global _crew_service
    if _crew_service is None:
        _crew_service = CrewService()
    return _crew_service
