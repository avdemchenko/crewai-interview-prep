"""
Feedback and analytics API endpoints.
"""

import json
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import get_db
from ..models.schemas import (
    FeedbackResponse,
    UserAnalyticsResponse,
    SessionExportRequest,
    ErrorResponse
)
from ..services import get_session_service

router = APIRouter(prefix="/api", tags=["feedback"])


@router.get(
    "/feedback/{session_id}",
    response_model=List[Dict[str, Any]],
    summary="Get session feedback",
    description="Get all feedback for questions in a session"
)
async def get_session_feedback(
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get all feedback for a session."""
    session_service = get_session_service()
    
    # Verify session exists
    session = await session_service.get_session(db, session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    try:
        # Get questions, answers, and feedback
        questions_data = await session_service.get_session_questions_and_answers(
            db, session_id
        )
        
        return questions_data
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve feedback: {str(e)}"
        )


@router.get(
    "/analytics/progress",
    response_model=UserAnalyticsResponse,
    summary="Get user analytics",
    description="Get comprehensive analytics for a user's interview performance"
)
async def get_user_analytics(
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get user analytics and progress."""
    session_service = get_session_service()
    
    try:
        analytics = await session_service.get_user_analytics(db, user_id)
        return analytics
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve analytics: {str(e)}"
        )


@router.post(
    "/feedback/export",
    summary="Export session report",
    description="Export a comprehensive report of an interview session"
)
async def export_session_report(
    request: SessionExportRequest,
    db: AsyncSession = Depends(get_db)
):
    """Export session report in specified format."""
    session_service = get_session_service()
    
    # Verify session exists
    session = await session_service.get_session(db, request.session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    try:
        # Get session data
        questions_data = await session_service.get_session_questions_and_answers(
            db, request.session_id
        )
        progress = await session_service.get_session_progress(db, request.session_id)
        
        # Build report data
        report_data = {
            "session_info": {
                "id": session.id,
                "user_id": session.user_id,
                "position": session.position,
                "company": session.company,
                "status": session.status.value,
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat()
            },
            "progress": {
                "total_questions": progress.total_questions if progress else 0,
                "answered_questions": progress.answered_questions if progress else 0,
                "average_score": progress.average_score if progress else 0.0
            },
            "questions_and_answers": []
        }
        
        # Process questions and answers
        for item in questions_data:
            question_item = {
                "question": {
                    "id": item["question"].id,
                    "category": item["question"].category.value,
                    "text": item["question"].question_text,
                    "asked_at": item["question"].asked_at.isoformat(),
                    "order_index": item["question"].order_index
                },
                "answer": None,
                "feedback": None
            }
            
            if item["answer"]:
                question_item["answer"] = {
                    "id": item["answer"].id,
                    "text": item["answer"].answer_text,
                    "submitted_at": item["answer"].submitted_at.isoformat()
                }
            
            if item["feedback"] and request.include_feedback:
                question_item["feedback"] = {
                    "id": item["feedback"].id,
                    "strengths": item["feedback"].strengths,
                    "improvements": item["feedback"].improvements,
                    "next_level_tips": item["feedback"].next_level_tips,
                    "score": item["feedback"].score,
                    "detailed_analysis": item["feedback"].detailed_analysis,
                    "created_at": item["feedback"].created_at.isoformat()
                }
            
            report_data["questions_and_answers"].append(question_item)
        
        if request.format == "json":
            # Return JSON response
            return Response(
                content=json.dumps(report_data, indent=2),
                media_type="application/json",
                headers={
                    "Content-Disposition": f"attachment; filename=interview_report_{request.session_id}.json"
                }
            )
        
        elif request.format == "pdf":
            # For PDF generation, we'd typically use a library like reportlab
            # For now, return a placeholder response
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail="PDF export not yet implemented. Use JSON format."
            )
        
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported export format. Use 'json' or 'pdf'."
            )
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export session report: {str(e)}"
        )


@router.get(
    "/feedback/summary/{session_id}",
    summary="Get session summary",
    description="Get a summary of session performance with key metrics"
)
async def get_session_summary(
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get a summary of session performance."""
    session_service = get_session_service()
    
    # Verify session exists
    session = await session_service.get_session(db, session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    try:
        # Get progress and detailed data
        progress = await session_service.get_session_progress(db, session_id)
        questions_data = await session_service.get_session_questions_and_answers(
            db, session_id
        )
        
        # Calculate category-wise performance
        category_performance = {}
        total_score = 0
        scored_answers = 0
        
        for item in questions_data:
            if item["feedback"]:
                category = item["question"].category.value
                score = item["feedback"].score
                
                if category not in category_performance:
                    category_performance[category] = {"scores": [], "count": 0}
                
                category_performance[category]["scores"].append(score)
                category_performance[category]["count"] += 1
                total_score += score
                scored_answers += 1
        
        # Calculate averages
        for category in category_performance:
            scores = category_performance[category]["scores"]
            category_performance[category]["average"] = sum(scores) / len(scores)
            category_performance[category]["best_score"] = max(scores)
            category_performance[category]["worst_score"] = min(scores)
        
        # Build summary
        summary = {
            "session_id": session_id,
            "status": session.status.value,
            "overall_metrics": {
                "total_questions": progress.total_questions if progress else 0,
                "answered_questions": progress.answered_questions if progress else 0,
                "completion_rate": (
                    (progress.answered_questions / progress.total_questions * 100)
                    if progress and progress.total_questions > 0 else 0
                ),
                "average_score": total_score / scored_answers if scored_answers > 0 else 0,
                "total_scored_answers": scored_answers
            },
            "category_performance": category_performance,
            "recommendations": []
        }
        
        # Generate recommendations
        if summary["overall_metrics"]["average_score"] < 6.0:
            summary["recommendations"].append(
                "Focus on providing more detailed examples in your responses"
            )
        
        if category_performance:
            weakest_category = min(
                category_performance.keys(),
                key=lambda k: category_performance[k]["average"]
            )
            if category_performance[weakest_category]["average"] < 6.0:
                summary["recommendations"].append(
                    f"Strengthen your {weakest_category} skills through targeted practice"
                )
        
        if summary["overall_metrics"]["completion_rate"] < 100:
            summary["recommendations"].append(
                "Complete the full interview session for comprehensive feedback"
            )
        
        return summary
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate session summary: {str(e)}"
        )
