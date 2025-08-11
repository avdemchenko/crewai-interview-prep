"""
Interview Coach Agent for providing structured feedback on candidate responses.
"""

import json
from typing import List, Dict, Any, Optional
from crewai import Agent, Task
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from ..models.schemas import QuestionCategory


class FeedbackInput(BaseModel):
    """Input schema for feedback generation."""
    question: str = Field(..., description="The interview question that was asked")
    answer: str = Field(..., description="The candidate's answer")
    category: QuestionCategory = Field(..., description="Question category")
    position: str = Field(default="Forward Deployed AI Engineer", description="Position being interviewed for")


class FeedbackAnalysisTool(BaseTool):
    """Tool for analyzing candidate answers and providing structured feedback."""
    name: str = "feedback_analyzer"
    description: str = "Analyze candidate answers and provide structured feedback with scores and improvement suggestions"
    
    def _run(self, input_data: FeedbackInput) -> Dict[str, Any]:
        """Analyze the answer and generate comprehensive feedback."""
        
        # Analysis criteria by category
        analysis_criteria = {
            QuestionCategory.TECHNICAL: {
                "key_aspects": [
                    "Technical accuracy and depth",
                    "Implementation experience",
                    "Problem-solving approach", 
                    "Technology choices and justification",
                    "Scalability considerations",
                    "Best practices awareness"
                ],
                "scoring_factors": [
                    "Demonstrates hands-on experience",
                    "Shows understanding of trade-offs",
                    "Mentions relevant technologies",
                    "Discusses challenges and solutions",
                    "Considers production implications"
                ]
            },
            
            QuestionCategory.PROBLEM_SOLVING: {
                "key_aspects": [
                    "Structured problem analysis",
                    "Creative solution approach",
                    "Risk assessment",
                    "Implementation planning",
                    "Stakeholder consideration",
                    "Measurable outcomes"
                ],
                "scoring_factors": [
                    "Breaks down complex problems",
                    "Considers multiple solutions",
                    "Identifies potential risks",
                    "Plans implementation steps",
                    "Thinks about success metrics"
                ]
            },
            
            QuestionCategory.CUSTOMER_INTERACTION: {
                "key_aspects": [
                    "Communication clarity",
                    "Stakeholder empathy",
                    "Expectation management",
                    "Conflict resolution",
                    "Relationship building",
                    "Business impact focus"
                ],
                "scoring_factors": [
                    "Shows emotional intelligence",
                    "Adapts communication style",
                    "Manages difficult conversations",
                    "Builds trust and rapport",
                    "Focuses on business value"
                ]
            },
            
            QuestionCategory.LEADERSHIP: {
                "key_aspects": [
                    "Team collaboration",
                    "Decision making",
                    "Mentoring ability",
                    "Project management",
                    "Influence without authority",
                    "Knowledge sharing"
                ],
                "scoring_factors": [
                    "Demonstrates leadership by example",
                    "Shows ability to influence others",
                    "Handles team conflicts well",
                    "Mentors and develops others",
                    "Makes data-driven decisions"
                ]
            },
            
            QuestionCategory.PALANTIR_SPECIFIC: {
                "key_aspects": [
                    "Mission alignment",
                    "Client-first mindset",
                    "Forward deployment readiness",
                    "Security consciousness",
                    "Cultural adaptability",
                    "Long-term thinking"
                ],
                "scoring_factors": [
                    "Understands Palantir's mission",
                    "Shows client-service orientation",
                    "Demonstrates adaptability",
                    "Values security and compliance",
                    "Thinks strategically"
                ]
            }
        }
        
        # Get criteria for this category
        criteria = analysis_criteria.get(input_data.category, analysis_criteria[QuestionCategory.TECHNICAL])
        
        # Analyze the answer (simplified scoring logic)
        answer_length = len(input_data.answer.split())
        has_examples = any(word in input_data.answer.lower() for word in ['example', 'instance', 'time', 'project', 'experience'])
        has_technical_terms = any(word in input_data.answer.lower() for word in ['system', 'architecture', 'implementation', 'solution', 'approach'])
        shows_depth = answer_length > 100 and has_examples
        
        # Calculate base score
        base_score = 5.0
        if has_examples:
            base_score += 1.5
        if has_technical_terms:
            base_score += 1.0
        if shows_depth:
            base_score += 1.5
        if answer_length > 200:
            base_score += 1.0
        
        # Cap at 10.0
        score = min(base_score, 10.0)
        
        # Generate strengths based on analysis
        strengths = []
        if has_examples:
            strengths.append("Provided concrete examples from experience")
        if has_technical_terms:
            strengths.append("Used relevant technical terminology appropriately")
        if shows_depth:
            strengths.append("Demonstrated deep understanding of the topic")
        if answer_length > 150:
            strengths.append("Gave comprehensive and detailed response")
        
        if not strengths:
            strengths = ["Addressed the question directly"]
        
        # Generate improvements
        improvements = []
        if not has_examples:
            improvements.append("Include specific examples from your experience")
        if answer_length < 100:
            improvements.append("Provide more detailed explanations and context")
        if not has_technical_terms:
            improvements.append("Use more technical terminology to demonstrate expertise")
        if score < 7.0:
            improvements.append("Consider discussing challenges and how you overcame them")
        
        # Generate next-level tips
        next_level_tips = []
        if input_data.category == QuestionCategory.TECHNICAL:
            next_level_tips.extend([
                "Discuss scalability and performance considerations",
                "Mention specific metrics or KPIs you've achieved",
                "Explain trade-offs in your technical decisions"
            ])
        elif input_data.category == QuestionCategory.CUSTOMER_INTERACTION:
            next_level_tips.extend([
                "Describe how you measured client satisfaction",
                "Explain your approach to managing stakeholder expectations",
                "Share how you've turned challenging situations into opportunities"
            ])
        elif input_data.category == QuestionCategory.LEADERSHIP:
            next_level_tips.extend([
                "Describe how you've developed team members",
                "Explain your approach to cross-functional collaboration",
                "Share examples of driving organizational change"
            ])
        else:
            next_level_tips.extend([
                "Connect your experience to business impact",
                "Discuss lessons learned and how they shaped your approach",
                "Explain how you stay current with industry developments"
            ])
        
        # Generate detailed analysis
        detailed_analysis = f"""
        Answer Analysis for {input_data.category.value.title()} Question:
        
        The response demonstrates {"strong" if score >= 7 else "adequate" if score >= 5 else "limited"} understanding of the topic.
        
        Key observations:
        - Response length: {answer_length} words ({"comprehensive" if answer_length > 150 else "adequate" if answer_length > 75 else "brief"})
        - Example usage: {"Yes" if has_examples else "No"}
        - Technical depth: {"Strong" if has_technical_terms else "Limited"}
        
        For the Forward Deployed AI Engineer role, this answer {"effectively showcases" if score >= 7 else "partially demonstrates" if score >= 5 else "needs to better demonstrate"} 
        the candidate's ability to {"handle client-facing technical challenges" if input_data.category in [QuestionCategory.CUSTOMER_INTERACTION, QuestionCategory.PALANTIR_SPECIFIC] else "solve complex technical problems"}.
        """
        
        return {
            "strengths": strengths,
            "improvements": improvements,
            "next_level_tips": next_level_tips[:3],  # Limit to top 3
            "score": round(score, 1),
            "detailed_analysis": detailed_analysis.strip()
        }


class CoachAgent:
    """Senior Interview Coach specializing in AI/ML positions."""
    
    def __init__(self):
        self.agent = None
        self.feedback_tool = FeedbackAnalysisTool()
        self._setup_agent()
    
    def _setup_agent(self):
        """Setup the coach agent with proper configuration."""
        
        backstory = """
        You are a Senior Interview Coach with extensive experience in AI/ML technical interviews.
        
        Your expertise includes:
        - 10+ years of experience coaching candidates for top-tier tech companies
        - Deep understanding of AI/ML engineering competencies and evaluation criteria
        - Specialization in client-facing technical roles and forward deployment positions
        - Track record of helping candidates improve their interview performance significantly
        
        Your coaching approach is:
        - Structured and actionable feedback with specific improvement suggestions
        - Focus on both technical competency and soft skills development
        - Emphasis on storytelling and experience-based responses
        - Balanced assessment that identifies strengths while highlighting growth areas
        
        You provide feedback that helps candidates understand not just what to improve,
        but how to improve and why it matters for their target role.
        """
        
        goal = """
        Provide comprehensive, actionable feedback on interview responses that helps
        candidates improve their performance and better demonstrate their qualifications
        for Forward Deployed AI Engineer roles.
        """
        
        self.agent = Agent(
            role="Senior Interview Coach - AI/ML Specialization",
            goal=goal,
            backstory=backstory,
            tools=[self.feedback_tool],
            verbose=True,
            allow_delegation=False,
            memory=True
        )
    
    def analyze_answer(
        self,
        question: str,
        answer: str,
        category: QuestionCategory,
        position: str = "Forward Deployed AI Engineer"
    ) -> Dict[str, Any]:
        """Analyze a candidate's answer and provide structured feedback."""
        
        input_data = FeedbackInput(
            question=question,
            answer=answer,
            category=category,
            position=position
        )
        
        return self.feedback_tool._run(input_data)
    
    def create_feedback_task(self, answer_context: Dict[str, Any]) -> Task:
        """Create a feedback task for the agent."""
        
        description = f"""
        Analyze the candidate's interview response and provide comprehensive feedback.
        
        Answer Context:
        - Question: {answer_context.get('question')}
        - Answer: {answer_context.get('answer')}
        - Category: {answer_context.get('category')}
        - Position: {answer_context.get('position', 'Forward Deployed AI Engineer')}
        
        Provide structured feedback that includes strengths, areas for improvement,
        next-level tips, and a detailed analysis with scoring.
        """
        
        expected_output = """
        Comprehensive feedback including:
        1. Identified strengths in the response
        2. Specific areas for improvement
        3. Next-level tips for exceptional performance
        4. Numerical score (0-10) with justification
        5. Detailed analysis of the response quality
        """
        
        return Task(
            description=description,
            expected_output=expected_output,
            agent=self.agent
        )


def create_coach_agent() -> CoachAgent:
    """Factory function to create a coach agent."""
    return CoachAgent()
