#!/usr/bin/env python3
"""
Basic Interview Example
Demonstrates how to use the FastAPI Interview Preparation System programmatically.
"""

import requests
import json
import time
from typing import Dict, Any

# Configuration
BASE_URL = "http://localhost:8000"
USER_ID = "demo_user_456"

def create_session() -> Dict[str, Any]:
    """Create a new interview session."""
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
    return session

def start_interview(session_id: str) -> Dict[str, Any]:
    """Start the interview and get the first question."""
    url = f"{BASE_URL}/api/interview/start"
    data = {"session_id": session_id}
    
    response = requests.post(url, json=data)
    response.raise_for_status()
    
    question = response.json()
    print(f"❓ First question ({question['category']}): {question['question_text']}")
    return question

def submit_answer(session_id: str, answer_text: str) -> Dict[str, Any]:
    """Submit an answer and get feedback."""
    url = f"{BASE_URL}/api/interview/answer"
    data = {
        "session_id": session_id,
        "answer_text": answer_text
    }
    
    response = requests.post(url, json=data)
    response.raise_for_status()
    
    result = response.json()
    feedback = result["feedback"]
    
    print(f"📊 Score: {feedback['score']}/10")
    print(f"💪 Strengths: {', '.join(feedback['strengths'])}")
    print(f"📈 Improvements: {', '.join(feedback['improvements'])}")
    
    return result

def get_next_question(session_id: str) -> Dict[str, Any]:
    """Get the next interview question."""
    url = f"{BASE_URL}/api/interview/next"
    data = {"session_id": session_id}
    
    response = requests.post(url, json=data)
    response.raise_for_status()
    
    question = response.json()
    print(f"❓ Next question ({question['category']}): {question['question_text']}")
    return question

def get_session_progress(session_id: str) -> Dict[str, Any]:
    """Get current session progress."""
    url = f"{BASE_URL}/api/interview/progress/{session_id}"
    
    response = requests.get(url)
    response.raise_for_status()
    
    progress = response.json()
    print(f"📈 Progress: {progress['answered_questions']}/{progress['total_questions']} questions")
    print(f"📊 Average Score: {progress.get('average_score', 'N/A')}")
    
    return progress

def main():
    """Run a complete interview example."""
    print("🚀 Starting FastAPI Interview Preparation Demo")
    print("=" * 50)
    
    try:
        # Step 1: Create session
        session = create_session()
        session_id = session["id"]
        
        # Step 2: Start interview
        question1 = start_interview(session_id)
        
        # Step 3: Submit first answer
        answer1 = """
        I have extensive experience implementing LLM workflows at production scale. 
        In my previous role at TechCorp, I led the deployment of a customer service AI system 
        that handled 50,000+ queries daily. Key challenges included:
        
        1. Latency: Achieved <200ms response time through model optimization and caching
        2. Cost: Reduced inference costs by 40% using dynamic batching and model compression  
        3. Quality: Implemented automated evaluation with 95% accuracy through prompt engineering
        4. Scale: Built auto-scaling infrastructure handling 10x traffic spikes
        
        The system improved customer satisfaction by 25% and reduced support costs by $2M annually.
        """
        
        print("\n💬 Submitting answer...")
        submit_answer(session_id, answer1.strip())
        
        # Step 4: Get next question
        print("\n" + "="*50)
        question2 = get_next_question(session_id)
        
        # Step 5: Submit second answer
        answer2 = """
        When diagnosing inconsistent LLM results in production, I follow a systematic approach:
        
        1. Data Analysis: Check input data distribution, identify edge cases, validate preprocessing
        2. Model Evaluation: Compare outputs across different model versions, check for drift
        3. Infrastructure: Verify serving infrastructure, check for resource constraints
        4. A/B Testing: Run controlled experiments to isolate variables
        5. Monitoring: Implement comprehensive logging and alerting
        
        For fixes, I'd implement ensemble methods, improve prompt engineering, add validation layers,
        and create feedback loops for continuous improvement. I've successfully resolved similar
        issues that improved consistency from 78% to 94%.
        """
        
        print("\n💬 Submitting second answer...")
        submit_answer(session_id, answer2.strip())
        
        # Step 6: Check final progress
        print("\n" + "="*50)
        get_session_progress(session_id)
        
        print(f"\n🎉 Interview demo completed! Session ID: {session_id}")
        print(f"🌐 View detailed feedback at: {BASE_URL}/api/feedback/{session_id}")
        
    except requests.exceptions.RequestException as e:
        print(f"❌ API Error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
