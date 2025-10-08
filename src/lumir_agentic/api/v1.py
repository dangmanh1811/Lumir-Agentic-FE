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
from fastapi.responses import StreamingResponse, FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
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

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000", "http://127.0.0.1:3000",
        "http://localhost:3001", "http://127.0.0.1:3001",
        "http://localhost:3002", "http://127.0.0.1:3002",
        "http://localhost:8009", "http://127.0.0.1:8009",
        "http://localhost:8081", "http://127.0.0.1:8081"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=os.path.join(frontend_path, "static")), name="static")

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

class UserInfo(BaseModel):
    name: str = Field(..., description="User's full name")
    account_number: str = Field(..., description="User's account number")
    date_of_birth: str = Field(..., description="User's birthday (dd/mm/yyyy format)")
    language: str = Field(default="vi", description="Response language (vi/en)")

class FrontendCallAgentRequest(BaseModel):
    message: str = Field(..., description="User's message to the agent")
    session_id: Optional[str] = Field(None, description="Session ID for conversation memory (None to create new session)")
    user_info: UserInfo = Field(..., description="User information")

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
        "full_name": request.name,  # Changed from "name" to "full_name"
        "account_number": request.account_number,
        "birthday": request.birthday,
        "language": request.language,
        "user_id": request.user_id
    }

def create_user_profile_from_frontend(request: FrontendCallAgentRequest, user_id: str) -> Dict[str, Any]:
    """Create user profile from frontend request data"""
    return {
        "full_name": request.user_info.name,  # Changed from "name" to "full_name"
        "account_number": request.user_info.account_number,
        "birthday": request.user_info.date_of_birth,
        "language": request.user_info.language,
        "user_id": user_id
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

@app.post("/api/v1/agent/call/stream")
async def call_agent_stream(request: FrontendCallAgentRequest):
    """
    Call the Lumir agent with streaming response
    Returns Server-Sent Events (SSE) stream
    """
    try:
        # Generate user_id from user info if not provided
        user_id = f"user_{request.user_info.account_number}"
        
        # Debug log
        logger.system_info(f"Received request with session_id: {request.session_id}")
        
        # Get or create session manager
        session_manager = get_session_manager(user_id)
        
        # Start or continue session
        if request.session_id:
            # Check if session exists in database by querying sessions table directly
            try:
                check_query = "SELECT session_id FROM sessions WHERE session_id = %s AND user_id = %s"
                session_exists = db_manager.db.execute_query_dict(check_query, (request.session_id, user_id), fetch=True)
                
                if session_exists:
                    # Session exists, load conversation history
                    session_manager.conversation_history = db_manager.get_history(
                        user_id, 
                        request.session_id
                    )
                    session_manager.current_session_id = request.session_id
                    session_manager.current_user_id = user_id
                    session_id = request.session_id
                    logger.system_info(f"Using existing session: {session_id}")
                else:
                    # Session doesn't exist in database, create it
                    logger.system_info(f"Session {request.session_id} not found in database, creating it")
                    query = """
                        INSERT INTO sessions (session_id, user_id, created_at, last_updated)
                        VALUES (%s, %s, %s, %s)
                    """
                    db_manager.db.execute_query(
                        query, 
                        (request.session_id, user_id, datetime.now(), datetime.now())
                    )
                    session_manager.current_session_id = request.session_id
                    session_manager.current_user_id = user_id
                    session_manager.conversation_history = []
                    session_id = request.session_id
                    logger.system_info(f"Created session in database: {session_id}")
            except Exception as e:
                logger.system_error(f"Failed to handle session {request.session_id}: {e}")
                # Fallback to creating new session
                session_id = session_manager.start_session(user_id)
        else:
            # Create new session
            session_id = session_manager.start_session(user_id)
        
        # Load configuration
        config = load_config()
        if not config["api_key"]:
            raise HTTPException(status_code=500, detail="OpenAI API key not configured")
        
        # Create user profile
        user_profile = create_user_profile_from_frontend(request, user_id)
        
        # Initialize agent
        agent = LumirAgent(
            model_name=config["model_name"],
            api_key=config["api_key"],
            base_url=config["base_url"],
            temperature=config["temperature"]
        )
        
        # Get conversation history as formatted string
        conversation_history = session_manager.get_formatted_history()
        logger.system_info(f"Conversation history length: {len(session_manager.conversation_history)} turns")
        if conversation_history:
            logger.system_info(f"Conversation history preview: {conversation_history[:200]}...")
        else:
            logger.system_info("No conversation history found")
        
        async def generate_stream():
            try:
                # Send initial metadata
                metadata = {
                    "session_id": session_id,
                    "session_created": request.session_id is None,
                    "user_id": user_id,
                    "timestamp": datetime.now().isoformat()
                }
                yield f"data: {json.dumps({'type': 'metadata', 'data': metadata})}\n\n"
                
                # Stream agent response
                full_response = ""
                tools_used = []
                tool_results = []
                
                async for chunk in agent.run_stream(
                    user_question=request.message,
                    conversation_history=conversation_history,
                    user_profile=user_profile
                ):
                    yield f"data: {json.dumps(chunk)}\n\n"
                    
                    # Collect full response for saving
                    if chunk.get("type") == "content":
                        full_response += chunk.get("content", "")
                
                # Get tools used from agent
                tools_used = getattr(agent, 'last_tools_used', [])
                tool_results = getattr(agent, 'last_tool_results', [])
                
                # Save conversation to session
                if full_response:
                    session_manager.add_conversation(
                        user_question=request.message,
                        agent_response=full_response,
                        tools_used=tools_used,
                        tool_results=tool_results
                    )
                
                # Send final metadata
                final_metadata = {
                    "account_number": request.user_info.account_number,
                    "language": request.user_info.language,
                    "user_name": request.user_info.name,
                    "birthday": request.user_info.date_of_birth,
                    "tools_used": tools_used,
                    "tool_results": tool_results,
                    "session_id": session_id,
                    "session_created": request.session_id is None
                }
                yield f"data: {json.dumps({'type': 'final_metadata', 'data': final_metadata})}\n\n"
                yield f"data: {json.dumps({'type': 'done'})}\n\n"
                
                logger.system_info(f"Streaming response completed for user {user_id}, session {session_id}")
                
            except Exception as e:
                logger.system_error(f"Error in streaming: {e}")
                yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.system_error(f"Failed to start streaming for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start streaming: {str(e)}")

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
                    "account_number": request.user_info.account_number,
                    "language": request.user_info.language,
                    "user_name": request.user_info.name,
                    "birthday": request.user_info.date_of_birth,
                    "tools_used": tools_used,
                    "tool_results": tool_results,
                    "session_id": session_id,
                    "session_created": request.session_id is None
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
# Redirect routes for legacy paths
@app.get("/css/{file_path:path}")
async def redirect_css(file_path: str):
    return RedirectResponse(url=f"/static/css/{file_path}", status_code=301)

@app.get("/js/{file_path:path}")
async def redirect_js(file_path: str):
    return RedirectResponse(url=f"/static/js/{file_path}", status_code=301)

@app.get("/@vite/client")
async def vite_client():
    """Handle Vite client requests (from browser extensions/cache) - return 204 No Content"""
    from fastapi import Response
    return Response(status_code=204)

@app.get("/")
async def root():
    """
    Serve the frontend application
    """
    frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "index.html")
    if os.path.exists(frontend_path):
        return FileResponse(frontend_path)
    else:
        return {
            "message": "Lumir Agentic API v1",
            "version": "1.0.0",
            "endpoints": {
                "/api/v1/sessions/create": "Create new session",
                "/api/v1/sessions/delete": "Delete session", 
                "/api/v1/agent/call": "Call agent (non-streaming)",
                "/api/v1/agent/call/stream": "Call agent (streaming)",
                "/api/v1/health": "Health check"
            }
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8009)