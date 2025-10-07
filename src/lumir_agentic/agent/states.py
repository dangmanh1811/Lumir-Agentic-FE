from typing import List, Dict, Any, Optional, TypedDict
from pydantic import BaseModel, Field
from langchain_core.messages import BaseMessage


class ConversationMessage(BaseModel):
    """Single conversation message"""
    role: str  # "user" or "assistant"
    content: str
    timestamp: Optional[str] = None


class ToolCall(BaseModel):
    """Tool call information"""
    tool_name: str
    parameters: Dict[str, Any]
    result: Optional[str] = None
    success: bool = True


class ReasoningStep(BaseModel):
    """Single reasoning step"""
    step: str
    reasoning: str
    action: Optional[str] = None


class Plan(BaseModel):
    """Execution plan"""
    goal: str
    steps: List[ReasoningStep]
    tools_needed: List[str]


class LumirAgentState(TypedDict):
    """Simplified state for single orchestrating agent"""
    # Input
    user_question: str
    conversation_history: List[ConversationMessage]
    user_profile: Optional[Dict[str, Any]]
    
    # Processing
    reasoning: List[ReasoningStep]
    plan: Optional[Plan]
    tool_calls: List[ToolCall]
    
    # Output
    final_response: str
    
    # Control
    current_step: str  # "reasoning", "planning", "tool_execution", "response_generation"
    is_complete: bool