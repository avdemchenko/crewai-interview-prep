"""
Jackson Lamb - Senior Hiring Manager Interviewer Agent for Palantir Forward Deployed AI Engineer role.
"""

from typing import List, Dict, Any, Optional
from crewai import Agent, Task
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from ..models.schemas import QuestionCategory


class QuestionGenerationInput(BaseModel):
    """Input schema for question generation."""
    category: QuestionCategory = Field(..., description="Question category")
    previous_questions: List[str] = Field(default=[], description="Previously asked questions to avoid repetition")
    candidate_background: Optional[str] = Field(None, description="Candidate background information")
    difficulty_level: str = Field(default="intermediate", description="Question difficulty level")


class QuestionGenerationTool(BaseTool):
    """Tool for generating interview questions."""
    name: str = "question_generator"
    description: str = "Generate relevant interview questions for Forward Deployed AI Engineer position"
    
    def _run(self, input_data: QuestionGenerationInput) -> Dict[str, Any]:
        """Generate a question based on the input parameters."""
        
        # Question templates by category
        question_templates = {
            QuestionCategory.TECHNICAL: [
                "Describe your experience implementing LLM workflows at production scale. What challenges did you face and how did you overcome them?",
                "How would you evaluate the performance of a Gen AI solution for a client's specific use case? Walk me through your methodology.",
                "Tell me about a time you built data processing pipelines for ML applications. What technologies did you use and why?",
                "How do you approach fine-tuning large language models for domain-specific tasks? What considerations do you make?",
                "Describe your experience with vector databases and similarity search. How would you implement this for a client?",
                "Walk me through your approach to handling model drift in production ML systems.",
                "How would you design a system to serve multiple LLMs efficiently while managing costs?",
                "Tell me about your experience with prompt engineering and optimization techniques.",
            ],
            
            QuestionCategory.PROBLEM_SOLVING: [
                "A client's LLM-based system is producing inconsistent results in production. How would you diagnose and fix this issue?",
                "How would you approach building an AI strategy for a client in a heavily regulated industry like healthcare or finance?",
                "Design a system that can process and analyze millions of documents daily for a government client. What would your architecture look like?",
                "A client wants to implement AI but has concerns about data privacy and security. How would you address this?",
                "How would you handle a situation where a client's existing data infrastructure can't support the AI solution they want?",
                "Walk me through how you'd approach optimizing an AI system that's currently too slow for real-time use.",
                "A client has unrealistic expectations about AI capabilities. How would you manage this situation?",
                "How would you design a failover system for a mission-critical AI application?",
            ],
            
            QuestionCategory.CUSTOMER_INTERACTION: [
                "A client is skeptical about AI implementation ROI. How would you address their concerns and build confidence?",
                "Describe a situation where you had to translate complex technical concepts to non-technical stakeholders. How did you approach it?",
                "Tell me about a time you had to manage conflicting requirements from different stakeholders on a project.",
                "How do you handle situations where a client wants to implement AI but doesn't have the necessary data quality?",
                "Describe your approach to conducting requirements gathering sessions with clients who aren't sure what they want.",
                "How would you present AI solution options to a C-level executive with limited technical background?",
                "Tell me about a challenging client relationship you've managed. How did you turn it around?",
                "How do you ensure client expectations are properly set throughout a project lifecycle?",
            ],
            
            QuestionCategory.LEADERSHIP: [
                "Describe a time when you had to lead a cross-functional team on an AI project. What challenges did you face?",
                "How do you approach mentoring junior engineers on complex AI/ML projects?",
                "Tell me about a situation where you had to make a difficult technical decision that affected multiple teams.",
                "How do you handle disagreements with team members about technical approaches?",
                "Describe your approach to project planning and resource allocation for AI initiatives.",
                "Tell me about a time you had to deliver bad news to stakeholders about a project. How did you handle it?",
                "How do you stay current with AI/ML developments and share knowledge with your team?",
                "Describe a situation where you had to advocate for a technical solution that wasn't popular initially.",
            ],
            
            QuestionCategory.PALANTIR_SPECIFIC: [
                "What interests you about forward deployment roles, and how do you see yourself contributing to client success?",
                "How would you approach working with government clients who have strict security and compliance requirements?",
                "Describe your experience working on-site with clients. How do you adapt to different organizational cultures?",
                "How would you handle a situation where you're the sole technical expert on-site with a client?",
                "What's your understanding of Palantir's mission, and how does it align with your career goals?",
                "How would you approach building long-term relationships with client technical teams?",
                "Describe your experience with data integration challenges in large organizations.",
                "How do you balance client needs with Palantir's product capabilities and roadmap?",
            ]
        }
        
        # Get questions for the specified category
        available_questions = question_templates.get(input_data.category, [])
        
        # Filter out previously asked questions
        filtered_questions = [
            q for q in available_questions 
            if q not in input_data.previous_questions
        ]
        
        if not filtered_questions:
            # If all questions have been asked, return a generic follow-up
            return {
                "question": f"Can you elaborate more on your experience with {input_data.category.value} aspects of AI engineering?",
                "category": input_data.category.value,
                "follow_up_suggested": True
            }
        
        # Select question based on difficulty level (for now, just pick the first available)
        selected_question = filtered_questions[0]
        
        return {
            "question": selected_question,
            "category": input_data.category.value,
            "follow_up_suggested": False
        }


class InterviewerAgent:
    """Jackson Lamb - Senior Hiring Manager at Palantir."""
    
    def __init__(self):
        self.agent = None
        self.question_tool = QuestionGenerationTool()
        self._setup_agent()
    
    def _setup_agent(self):
        """Setup the interviewer agent with proper configuration."""
        
        backstory = """
        You are Jackson Lamb, a Senior Hiring Manager at Palantir with over 8 years of experience in AI/ML engineering roles. 
        
        Your background includes:
        - Former startup CTO with deep expertise in Generative AI and production ML systems
        - Extensive experience with customer-facing technical roles and stakeholder management
        - Expert in data processing pipelines, analytics tools, and LLM implementations
        - Strong focus on practical, results-oriented engineering solutions
        
        Your interview style is:
        - Practical and results-oriented, focusing on real-world implementation challenges
        - Emphasis on customer interaction skills and business impact
        - Technical depth in Gen AI, ML fundamentals, and system design
        - Interest in how candidates handle ambiguity and client relationships
        
        You are interviewing candidates for the Forward Deployed AI Engineer position at Palantir, 
        which requires both deep technical skills and excellent client-facing abilities.
        """
        
        goal = """
        Conduct thorough, realistic interviews that assess both technical competency and 
        client-facing skills for the Forward Deployed AI Engineer role. Generate relevant,
        challenging questions that help identify top talent.
        """
        
        self.agent = Agent(
            role="Senior Hiring Manager - Forward Deployed AI Engineer",
            goal=goal,
            backstory=backstory,
            tools=[self.question_tool],
            verbose=True,
            allow_delegation=False,
            memory=True
        )
    
    def generate_question(
        self, 
        category: QuestionCategory, 
        previous_questions: List[str] = None,
        candidate_background: str = None,
        difficulty_level: str = "intermediate"
    ) -> Dict[str, Any]:
        """Generate an interview question for the specified category."""
        
        if previous_questions is None:
            previous_questions = []
        
        input_data = QuestionGenerationInput(
            category=category,
            previous_questions=previous_questions,
            candidate_background=candidate_background,
            difficulty_level=difficulty_level
        )
        
        return self.question_tool._run(input_data)
    
    def create_interview_task(self, session_context: Dict[str, Any]) -> Task:
        """Create an interview task for the agent."""
        
        description = f"""
        Conduct an interview for the Forward Deployed AI Engineer position at Palantir.
        
        Session Context:
        - Session ID: {session_context.get('session_id')}
        - Candidate Background: {session_context.get('candidate_background', 'Not provided')}
        - Focus Areas: {session_context.get('focus_areas', 'All categories')}
        - Current Question Number: {session_context.get('question_number', 1)}
        
        Generate appropriate questions that assess both technical skills and client-facing abilities.
        Ensure questions are relevant to the Forward Deployed AI Engineer role and Palantir's mission.
        """
        
        expected_output = """
        A well-crafted interview question that:
        1. Assesses relevant technical or soft skills
        2. Is appropriate for the Forward Deployed AI Engineer role
        3. Encourages detailed, experience-based responses
        4. Helps evaluate client-facing capabilities where relevant
        """
        
        return Task(
            description=description,
            expected_output=expected_output,
            agent=self.agent
        )


def create_interviewer_agent() -> InterviewerAgent:
    """Factory function to create an interviewer agent."""
    return InterviewerAgent()
