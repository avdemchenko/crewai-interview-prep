#!/usr/bin/env python3
"""
WebSocket Interview Example
Demonstrates real-time interview interaction using WebSockets.
"""

import asyncio
import json
import websockets
import requests
from typing import Dict, Any

# Configuration
BASE_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000"
USER_ID = "websocket_user_789"

async def create_session_sync() -> str:
    """Create a session using regular HTTP request."""
    url = f"{BASE_URL}/api/sessions/"
    data = {
        "user_id": USER_ID,
        "position": "Forward Deployed AI Engineer",
        "company": "Palantir"
    }
    
    response = requests.post(url, json=data)
    response.raise_for_status()
    
    session = response.json()
    print(f"✅ Created session: {session['id']}")
    return session["id"]

async def websocket_interview_demo():
    """Demonstrate WebSocket-based interview interaction."""
    
    print("🚀 Starting WebSocket Interview Demo")
    print("=" * 50)
    
    # Create session first
    session_id = await create_session_sync()
    
    # Connect to WebSocket
    ws_url = f"{WS_URL}/ws/interview/{session_id}"
    
    try:
        async with websockets.connect(ws_url) as websocket:
            print(f"🔌 Connected to WebSocket: {ws_url}")
            
            # Listen for welcome message
            welcome_msg = await websocket.recv()
            welcome_data = json.loads(welcome_msg)
            print(f"📩 {welcome_data['type']}: {welcome_data['data']['message']}")
            
            # Request current question
            await websocket.send(json.dumps({
                "type": "get_current_question",
                "data": {}
            }))
            
            # Wait for question or start interview
            response = await websocket.recv()
            response_data = json.loads(response)
            
            if response_data["type"] == "no_current_question":
                print("🔄 No current question, starting interview...")
                
                # Start interview via HTTP first
                start_url = f"{BASE_URL}/api/interview/start"
                start_response = requests.post(start_url, json={"session_id": session_id})
                start_response.raise_for_status()
                
                # Now request the question via WebSocket
                await websocket.send(json.dumps({
                    "type": "get_current_question",
                    "data": {}
                }))
                
                response = await websocket.recv()
                response_data = json.loads(response)
            
            if response_data["type"] == "current_question":
                question = response_data["data"]["question"]
                print(f"❓ Question ({question['category']}): {question['text']}")
                
                # Submit an answer
                sample_answer = """
                I have significant experience with production LLM systems. At my previous company,
                I implemented a customer service AI that processed 25,000 queries daily. The main
                challenges were:
                
                1. Latency optimization - solved with model quantization and caching (reduced to 150ms)
                2. Cost management - implemented smart routing saving 35% on inference costs  
                3. Quality assurance - built automated evaluation achieving 92% accuracy
                4. Scalability - designed auto-scaling handling 5x traffic spikes
                
                The system improved customer satisfaction by 30% and saved $1.5M annually.
                """
                
                print(f"💬 Submitting answer via WebSocket...")
                await websocket.send(json.dumps({
                    "type": "submit_answer",
                    "data": {"answer_text": sample_answer.strip()}
                }))
                
                # Wait for acknowledgment
                ack_msg = await websocket.recv()
                ack_data = json.loads(ack_msg)
                print(f"✅ {ack_data['data']['message']}")
                
                # Wait for feedback
                feedback_msg = await websocket.recv()
                feedback_data = json.loads(feedback_msg)
                
                if feedback_data["type"] == "feedback_ready":
                    feedback = feedback_data["data"]["feedback"]
                    print(f"📊 Score: {feedback['score']}/10")
                    print(f"💪 Strengths: {', '.join(feedback['strengths'])}")
                    print(f"📈 Improvements: {', '.join(feedback['improvements'])}")
                
                # Request next question
                print(f"\n🔄 Requesting next question...")
                await websocket.send(json.dumps({
                    "type": "request_next_question",
                    "data": {}
                }))
                
                # Wait for response
                next_response = await websocket.recv()
                next_data = json.loads(next_response)
                
                if next_data["type"] == "generating_question":
                    print(f"⏳ {next_data['data']['message']}")
                    
                    # Wait for the actual question
                    question_response = await websocket.recv()
                    question_data = json.loads(question_response)
                    
                    if question_data["type"] == "next_question":
                        next_question = question_data["data"]["question"]
                        print(f"❓ Next question ({next_question['category']}): {next_question['text']}")
                
                # Get progress
                print(f"\n📊 Getting progress...")
                await websocket.send(json.dumps({
                    "type": "get_progress",
                    "data": {}
                }))
                
                progress_response = await websocket.recv()
                progress_data = json.loads(progress_response)
                
                if progress_data["type"] == "progress_update":
                    progress = progress_data["data"]
                    print(f"📈 Progress: {progress['answered_questions']}/{progress['total_questions']} questions")
                    print(f"📊 Average Score: {progress.get('average_score', 'N/A')}")
                    print(f"📋 Status: {progress['status']}")
            
            print(f"\n🎉 WebSocket demo completed!")
            print(f"🔗 Session ID: {session_id}")
            
    except websockets.exceptions.ConnectionClosed:
        print("❌ WebSocket connection closed")
    except Exception as e:
        print(f"❌ Error: {e}")

async def main():
    """Run the WebSocket demo."""
    await websocket_interview_demo()

if __name__ == "__main__":
    asyncio.run(main())
