"""
WebSocket endpoints for real-time interview communication.
"""

import json
import asyncio
from typing import Dict, Set
from fastapi import WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .models import get_db
from .models.schemas import WebSocketMessage, InterviewMessage
from .services import get_session_service, get_crew_service


class ConnectionManager:
    """Manages WebSocket connections for interview sessions."""
    
    def __init__(self):
        # Store active connections by session_id
        self.active_connections: Dict[str, Set[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, session_id: str):
        """Accept a WebSocket connection and add to session."""
        await websocket.accept()
        
        if session_id not in self.active_connections:
            self.active_connections[session_id] = set()
        
        self.active_connections[session_id].add(websocket)
    
    def disconnect(self, websocket: WebSocket, session_id: str):
        """Remove WebSocket connection from session."""
        if session_id in self.active_connections:
            self.active_connections[session_id].discard(websocket)
            
            # Clean up empty session
            if not self.active_connections[session_id]:
                del self.active_connections[session_id]
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        """Send message to specific WebSocket."""
        try:
            await websocket.send_text(message)
        except Exception:
            # Connection might be closed
            pass
    
    async def broadcast_to_session(self, message: str, session_id: str):
        """Broadcast message to all connections in a session."""
        if session_id in self.active_connections:
            disconnected = set()
            
            for connection in self.active_connections[session_id]:
                try:
                    await connection.send_text(message)
                except Exception:
                    # Mark for removal if connection is dead
                    disconnected.add(connection)
            
            # Clean up dead connections
            for connection in disconnected:
                self.active_connections[session_id].discard(connection)
    
    def get_session_connection_count(self, session_id: str) -> int:
        """Get number of active connections for a session."""
        return len(self.active_connections.get(session_id, set()))


# Global connection manager
manager = ConnectionManager()


class WebSocketHandler:
    """Handles WebSocket message processing for interview sessions."""
    
    def __init__(self, session_id: str, websocket: WebSocket, db: AsyncSession):
        self.session_id = session_id
        self.websocket = websocket
        self.db = db
        self.session_service = get_session_service()
        self.crew_service = get_crew_service()
    
    async def send_message(self, message_type: str, data: dict):
        """Send a structured message to the client."""
        message = {
            "type": message_type,
            "session_id": self.session_id,
            "data": data,
            "timestamp": asyncio.get_event_loop().time()
        }
        await manager.send_personal_message(json.dumps(message), self.websocket)
    
    async def handle_message(self, message: dict):
        """Handle incoming WebSocket message."""
        message_type = message.get("type")
        data = message.get("data", {})
        
        try:
            if message_type == "get_current_question":
                await self.handle_get_current_question()
            
            elif message_type == "submit_answer":
                await self.handle_submit_answer(data)
            
            elif message_type == "request_next_question":
                await self.handle_request_next_question()
            
            elif message_type == "get_progress":
                await self.handle_get_progress()
            
            elif message_type == "ping":
                await self.handle_ping()
            
            else:
                await self.send_message("error", {
                    "message": f"Unknown message type: {message_type}"
                })
                
        except Exception as e:
            await self.send_message("error", {
                "message": f"Error processing message: {str(e)}"
            })
    
    async def handle_get_current_question(self):
        """Handle request for current question."""
        progress = await self.session_service.get_session_progress(
            self.db, self.session_id
        )
        
        if progress and progress.current_question:
            await self.send_message("current_question", {
                "question": {
                    "id": progress.current_question.id,
                    "text": progress.current_question.question_text,
                    "category": progress.current_question.category.value,
                    "order_index": progress.current_question.order_index
                }
            })
        else:
            await self.send_message("no_current_question", {
                "message": "No current question available"
            })
    
    async def handle_submit_answer(self, data: dict):
        """Handle answer submission."""
        answer_text = data.get("answer_text", "").strip()
        
        if not answer_text:
            await self.send_message("error", {
                "message": "Answer text is required"
            })
            return
        
        # Get current question
        progress = await self.session_service.get_session_progress(
            self.db, self.session_id
        )
        
        if not progress or not progress.current_question:
            await self.send_message("error", {
                "message": "No current question to answer"
            })
            return
        
        current_question = progress.current_question
        
        # Send acknowledgment
        await self.send_message("answer_received", {
            "message": "Answer received, generating feedback..."
        })
        
        # Save answer
        answer_db = await self.crew_service.save_answer_to_db(
            db=self.db,
            question_id=current_question.id,
            answer_text=answer_text
        )
        
        # Generate feedback (this might take a moment)
        feedback_data = await self.crew_service.analyze_answer(
            question=current_question.question_text,
            answer=answer_text,
            category=current_question.category
        )
        
        # Save feedback
        feedback_db = await self.crew_service.save_feedback_to_db(
            db=self.db,
            answer_id=answer_db.id,
            feedback_data=feedback_data
        )
        
        # Send feedback to client
        await self.send_message("feedback_ready", {
            "answer_id": answer_db.id,
            "feedback": {
                "strengths": feedback_data["strengths"],
                "improvements": feedback_data["improvements"],
                "next_level_tips": feedback_data["next_level_tips"],
                "score": feedback_data["score"],
                "detailed_analysis": feedback_data["detailed_analysis"]
            }
        })
    
    async def handle_request_next_question(self):
        """Handle request for next question."""
        # Check current progress
        progress = await self.session_service.get_session_progress(
            self.db, self.session_id
        )
        
        if not progress:
            await self.send_message("error", {
                "message": "Session not found"
            })
            return
        
        # Check if we've reached the maximum
        from .config import settings
        if progress.total_questions >= settings.max_questions_per_session:
            await self.send_message("interview_completed", {
                "message": "Interview completed - maximum questions reached",
                "final_score": progress.average_score
            })
            return
        
        # Send loading message
        await self.send_message("generating_question", {
            "message": "Generating next question..."
        })
        
        # Get previous questions
        previous_questions = await self.crew_service.get_session_questions(
            self.db, self.session_id
        )
        
        # Generate next question
        from .models.schemas import QuestionCategory
        categories = list(QuestionCategory)
        category = categories[progress.total_questions % len(categories)]
        
        question_data = await self.crew_service.generate_question(
            session_id=self.session_id,
            category=category,
            previous_questions=previous_questions
        )
        
        # Save question
        question_db = await self.crew_service.save_question_to_db(
            db=self.db,
            session_id=self.session_id,
            question_data=question_data,
            order_index=progress.total_questions + 1
        )
        
        # Send new question
        await self.send_message("next_question", {
            "question": {
                "id": question_db.id,
                "text": question_db.question_text,
                "category": question_db.category.value,
                "order_index": question_db.order_index
            }
        })
    
    async def handle_get_progress(self):
        """Handle progress request."""
        progress = await self.session_service.get_session_progress(
            self.db, self.session_id
        )
        
        if progress:
            await self.send_message("progress_update", {
                "total_questions": progress.total_questions,
                "answered_questions": progress.answered_questions,
                "average_score": progress.average_score,
                "status": progress.status.value
            })
        else:
            await self.send_message("error", {
                "message": "Could not retrieve progress"
            })
    
    async def handle_ping(self):
        """Handle ping message."""
        await self.send_message("pong", {
            "message": "Connection alive"
        })


async def websocket_endpoint(
    websocket: WebSocket,
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """WebSocket endpoint for real-time interview interaction."""
    
    # Verify session exists
    session_service = get_session_service()
    session = await session_service.get_session(db, session_id)
    
    if not session:
        await websocket.close(code=1008, reason="Session not found")
        return
    
    # Connect to WebSocket
    await manager.connect(websocket, session_id)
    handler = WebSocketHandler(session_id, websocket, db)
    
    # Send welcome message
    await handler.send_message("connected", {
        "message": f"Connected to interview session {session_id}",
        "session_info": {
            "position": session.position,
            "company": session.company,
            "status": session.status.value
        }
    })
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                await handler.handle_message(message)
            except json.JSONDecodeError:
                await handler.send_message("error", {
                    "message": "Invalid JSON format"
                })
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, session_id)
    except Exception as e:
        await handler.send_message("error", {
            "message": f"WebSocket error: {str(e)}"
        })
        manager.disconnect(websocket, session_id)
