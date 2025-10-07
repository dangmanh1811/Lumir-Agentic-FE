"""
FastAPI v1 endpoints for Lumir Agentic System
Provides session management and agent interaction APIs
"""

import os
import json
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from ..database.manager import DatabaseManager
from ..utils.session_manager import SessionManager
from ..agent.graph import LumirAgent
from ..utils.logger import logger

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Lumir Agentic API",
    description="API for Lumir AI Agent System",
    version="1.0.0"
)

# Global variables for database and session management
db_manager = None
session_managers: Dict[str, SessionManager] = {}

# Pydantic models for request/response
class CreateSessionRequest(BaseModel):
    user_id: str = Field(..., description="Unique user identifier")
    
class CreateSessionResponse(BaseModel):
    session_id: str = Field(..., description="Created session ID")
    user_id: str = Field(..., description="User ID")
    message: str = Field(..., description="Success message")

class DeleteSessionRequest(BaseModel):
    user_id: str = Field(..., description="User ID")
    session_id: str = Field(..., description="Session ID to delete")

class DeleteSessionResponse(BaseModel):
    message: str = Field(..., description="Success/error message")
    deleted: bool = Field(..., description="Whether deletion was successful")

class CallAgentRequest(BaseModel):
    user_question: str = Field(..., description="User's question to the agent")
    account_number: str = Field(..., description="User's account number")
    language: str = Field(default="vi", description="Response language (vi/en)")
    name: str = Field(..., description="User's full name")
    birthday: str = Field(..., description="User's birthday (dd/mm/yyyy format)")
    user_id: str = Field(..., description="Unique user identifier")
    memory_session_id: Optional[str] = Field(..., description="Session ID for conversation memory (None to create new session)")

class CallAgentResponse(BaseModel):
    response: str = Field(..., description="Agent's response")
    session_id: str = Field(..., description="Session ID used")
    user_id: str = Field(..., description="User ID")
    timestamp: str = Field(..., description="Response timestamp")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

# Startup event to initialize database
@app.on_event("startup")
async def startup_event():
    """Initialize database connection and global components"""
    global db_manager
    try:
        db_manager = DatabaseManager()
        logger.system_info("Database manager initialized successfully")
    except Exception as e:
        logger.system_error(f"Failed to initialize database manager: {e}")
        raise

# Shutdown event to cleanup
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup resources on shutdown"""
    global db_manager, session_managers
    try:
        if db_manager:
            db_manager.close()
        session_managers.clear()
        logger.system_info("API shutdown completed")
    except Exception as e:
        logger.system_error(f"Error during shutdown: {e}")

def get_session_manager(user_id: str) -> SessionManager:
    """Get or create session manager for user"""
    global session_managers, db_manager
    
    if user_id not in session_managers:
        session_managers[user_id] = SessionManager(
            db_manager=db_manager,
            max_conversations=10
        )
    return session_managers[user_id]

def load_config() -> Dict[str, Any]:
    """Load configuration from environment variables"""
    return {
        "model_name": os.getenv("MODEL_NAME", "gpt-4"),
        "api_key": os.getenv("API_KEY"),
        "base_url": os.getenv("BASE_URL"),
        "temperature": float(os.getenv("TEMPERATURE", "0.7"))
    }

def create_user_profile(request: CallAgentRequest) -> Dict[str, Any]:
    """Create user profile from request data"""
    return {
        "full_name": request.name,
        "account_number": request.account_number,
        "birthday": request.birthday,
        "language": request.language,
        "user_id": request.user_id
    }

# API Endpoints

@app.post("/api/v1/sessions/create", response_model=CreateSessionResponse)
async def create_session(request: CreateSessionRequest):
    """
    Create a new session for a user
    """
    try:
        session_manager = get_session_manager(request.user_id)
        session_id = session_manager.start_session(request.user_id)
        
        logger.session_created(f"Session created: {session_id} for user: {request.user_id}")
        
        return CreateSessionResponse(
            session_id=session_id,
            user_id=request.user_id,
            message="Session created successfully"
        )
    except Exception as e:
        logger.system_error(f"Failed to create session for user {request.user_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create session: {str(e)}")

@app.delete("/api/v1/sessions/delete", response_model=DeleteSessionResponse)
async def delete_session(request: DeleteSessionRequest):
    """
    Delete a specific session for a user
    """
    try:
        # Delete from database
        success = db_manager.delete_session(request.user_id, request.session_id)
        
        # Remove from memory if exists
        if request.user_id in session_managers:
            session_manager = session_managers[request.user_id]
            if session_manager.current_session_id == request.session_id:
                session_manager.current_session_id = None
                session_manager.conversation_history = []
        
        if success:
            logger.system_info(f"Session deleted: {request.session_id} for user: {request.user_id}")
            return DeleteSessionResponse(
                message="Session deleted successfully",
                deleted=True
            )
        else:
            return DeleteSessionResponse(
                message="Session not found or already deleted",
                deleted=False
            )
    except Exception as e:
        logger.system_error(f"Failed to delete session {request.session_id} for user {request.user_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete session: {str(e)}")

@app.post("/api/v1/agent/call", response_model=CallAgentResponse)
async def call_agent(request: CallAgentRequest, background_tasks: BackgroundTasks):
    """
    Call the Lumir agent with user question and context
    Dynamic async processing with comprehensive user profile
    """
    try:
        # Get or create session manager
        session_manager = get_session_manager(request.user_id)
        
        # Start or continue session
        if request.memory_session_id:
            # Use existing session
            session_manager.current_session_id = request.memory_session_id
            session_manager.current_user_id = request.user_id
            # Load conversation history
            session_manager.conversation_history = db_manager.get_history(
                request.user_id, 
                request.memory_session_id
            )
            session_id = request.memory_session_id
        else:
            # Create new session
            session_id = session_manager.start_session(request.user_id)
            request.memory_session_id = session_id
        
        # Load configuration
        config = load_config()
        if not config["api_key"]:
            raise HTTPException(status_code=500, detail="OpenAI API key not configured")
        
        # Create user profile
        user_profile = create_user_profile(request)
        
        # Initialize agent
        agent = LumirAgent(
            model_name=config["model_name"],
            api_key=config["api_key"],
            base_url=config["base_url"],
            temperature=config["temperature"]
        )
        
        # Get conversation history as formatted string
        conversation_history = session_manager.get_formatted_history()
        
        # Call agent asynchronously
        async def process_agent_call():
            try:
                # Get agent response
                response = await asyncio.to_thread(
                    agent.run,
                    user_question=request.user_question,
                    conversation_history=conversation_history,
                    user_profile=user_profile
                )
                
                # Extract response text
                agent_response = str(response)
                
                # Get tools used from agent
                tools_used = getattr(agent, 'last_tools_used', [])
                tool_results = getattr(agent, 'last_tool_results', [])
                
                # Create metadata
                metadata = {
                    "account_number": request.account_number,
                    "language": request.language,
                    "user_name": request.name,
                    "birthday": request.birthday,
                    "tools_used": tools_used,
                    "tool_results": tool_results,
                    "session_id": session_id,
                    "session_created": request.memory_session_id is None
                }
                
                # Save conversation to session
                session_manager.add_conversation(
                    user_question=request.user_question,
                    agent_response=agent_response,
                    tools_used=tools_used,
                    tool_results=tool_results
                )
                
                logger.system_info(f"Agent response generated for user {request.user_id}, session {session_id}")
                
                return agent_response, metadata
                
            except Exception as e:
                logger.system_error(f"Error in agent processing: {e}")
                raise
        
        # Execute agent call
        agent_response, metadata = await process_agent_call()
        
        # Prepare response
        response = CallAgentResponse(
            response=agent_response,
            session_id=session_id,
            user_id=request.user_id,
            timestamp=datetime.now().isoformat(),
            metadata=metadata
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.system_error(f"Failed to process agent call for user {request.user_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process agent call: {str(e)}")

# Health check endpoint
@app.get("/api/v1/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check database connection
        db_status = "connected" if db_manager and db_manager.connection.is_connected() else "disconnected"
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "database": db_status,
            "active_sessions": len(session_managers)
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Lumir Agentic API v1",
        "version": "1.0.0",
        "endpoints": {
            "create_session": "/api/v1/sessions/create",
            "delete_session": "/api/v1/sessions/delete", 
            "call_agent": "/api/v1/agent/call",
            "health": "/api/v1/health"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8009)