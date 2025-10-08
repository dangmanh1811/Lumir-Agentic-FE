import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict

# Database manager will be passed as parameter to avoid circular imports
from ..utils.logger import logger


@dataclass
class ConversationTurn:
    """Represents a single conversation turn"""
    timestamp: datetime
    user_message: str
    assistant_response: str
    metadata: Optional[Dict[str, Any]] = None
    
    # Backward compatibility properties
    @property
    def user_question(self) -> str:
        return self.user_message
    
    @property
    def agent_response(self) -> str:
        return self.assistant_response
    
    @property
    def tools_used(self) -> List[str]:
        if self.metadata and 'tools_used' in self.metadata:
            return self.metadata['tools_used']
        return []
    
    @property
    def tool_results(self) -> List[Dict[str, Any]]:
        if self.metadata and 'tool_results' in self.metadata:
            return self.metadata['tool_results']
        return []


class SessionManager:
    """Manages conversation sessions and memory using PostgreSQL"""
    
    def __init__(self, db_manager, session_dir: str = "sessions", max_conversations: int = 10):
        # Keep session_dir for backward compatibility but don't use it
        self.session_dir = session_dir
        self.max_conversations = max_conversations
        self.current_session_id = None
        self.current_user_id = None
        self.conversation_history: List[ConversationTurn] = []
        
        # Initialize database manager
        self.db_manager = db_manager
        
        logger.system_info("SessionManager initialized with PostgreSQL backend")
    
    def start_session(self, user_id: str = "default") -> str:
        """Start a new session or load existing one"""
        try:
            self.current_user_id = user_id
            
            # Try to get latest session for this user
            latest_session_id = self.db_manager.get_latest_session(user_id)
            
            if latest_session_id:
                # Load existing session
                self.current_session_id = latest_session_id
                self.conversation_history = self.db_manager.get_history(user_id, latest_session_id)
                logger.system_info(f"Loaded existing session: {latest_session_id} for user: {user_id}")
            else:
                # Create new session
                self.current_session_id = self.db_manager.create_session_id(user_id)
                self.conversation_history = []
                logger.system_info(f"Created new session: {self.current_session_id} for user: {user_id}")
            
            return self.current_session_id
            
        except Exception as e:
            logger.system_error(f"Failed to start session for user {user_id}: {e}")
            # Fallback to old behavior
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.current_session_id = f"{user_id}_{timestamp}"
            self.current_user_id = user_id
            self.conversation_history = []
            return self.current_session_id
    
    def add_conversation(self, user_question: str, agent_response: str, 
                        tools_used: List[str] = None, tool_results: List[Dict[str, Any]] = None):
        """Add a new conversation turn to the session"""
        try:
            # Create metadata for tools
            metadata = {}
            if tools_used:
                metadata['tools_used'] = tools_used
            if tool_results:
                metadata['tool_results'] = tool_results
            
            conversation = ConversationTurn(
                timestamp=datetime.now(),
                user_message=user_question,
                assistant_response=agent_response,
                metadata=metadata if metadata else None
            )
            
            # Save to database
            if self.current_session_id and self.current_user_id:
                self.db_manager.save_conversation(
                    self.current_user_id, 
                    self.current_session_id, 
                    conversation
                )
                logger.system_info(f"Saved conversation to database for session: {self.current_session_id}")
            
            # Update local history
            self.conversation_history.append(conversation)
            
            # Keep only the last max_conversations in memory
            if len(self.conversation_history) > self.max_conversations:
                self.conversation_history = self.conversation_history[-self.max_conversations:]
                
        except Exception as e:
            logger.system_error(f"Failed to add conversation: {e}")
            # Fallback: still add to local history
            conversation = ConversationTurn(
                timestamp=datetime.now(),
                user_message=user_question,
                assistant_response=agent_response,
                metadata={'tools_used': tools_used or [], 'tool_results': tool_results or []}
            )
            self.conversation_history.append(conversation)
    
    def get_conversation_history(self, limit: int = None) -> List[ConversationTurn]:
        """Get conversation history"""
        if limit:
            return self.conversation_history[-limit:]
        return self.conversation_history
    
    def get_formatted_history(self, limit: int = 5) -> str:
        """Get formatted conversation history for context"""
        recent_conversations = self.get_conversation_history(limit)
        
        if not recent_conversations:
            return ""
        
        formatted = "=== LỊCH SỬ HỘI THOẠI GẦN ĐÂY ===\n"
        formatted += "Thứ tự: từ cũ nhất đến mới nhất\n"
        
        for i, conv in enumerate(recent_conversations, 1):
            formatted += f"\n[{i}] Người dùng: {conv.user_message}\n"
            formatted += f"    Lumir: {conv.assistant_response[:200]}{'...' if len(conv.assistant_response) > 200 else ''}\n"
            if hasattr(conv, 'metadata') and conv.metadata and conv.metadata.get('tools_used'):
                formatted += f"    Tools sử dụng: {', '.join(conv.metadata['tools_used'])}\n"
        
        # Thêm thông tin về tin nhắn mới nhất
        if recent_conversations:
            latest_msg = recent_conversations[-1].user_message
            formatted += f"\n>>> TIN NHẮN MỚI NHẤT: {latest_msg}\n"
        
        formatted += "\n=== KẾT THÚC LỊCH SỬ ===\n"
        return formatted
    
    def get_last_question(self) -> Optional[str]:
        """Get the last user question"""
        if self.conversation_history:
            return self.conversation_history[-1].user_message
        return None
    
    def get_last_response(self) -> Optional[str]:
        """Get the last agent response"""
        if self.conversation_history:
            return self.conversation_history[-1].assistant_response
        return None
    
    def search_conversations(self, keyword: str, limit: int = 3) -> List[ConversationTurn]:
        """Search for conversations containing a keyword"""
        try:
            # Try to search in database first
            if self.current_session_id and self.current_user_id:
                all_conversations = self.db_manager.get_history(self.current_user_id, self.current_session_id)
                results = []
                for conv in reversed(all_conversations):
                    if (keyword.lower() in conv.user_message.lower() or 
                        keyword.lower() in conv.assistant_response.lower()):
                        results.append(conv)
                        if len(results) >= limit:
                            break
                return results
        except Exception as e:
            logger.system_error(f"Failed to search in database: {e}")
        
        # Fallback to local search
        results = []
        for conv in reversed(self.conversation_history):
            if (keyword.lower() in conv.user_question.lower() or 
                keyword.lower() in conv.agent_response.lower()):
                results.append(conv)
                if len(results) >= limit:
                    break
        return results
    
    def _save_session(self):
        """Save current session (legacy method for backward compatibility)"""
        if not self.current_session_id:
            return
        
        # Database saving is now handled in add_conversation method
        # This method is kept for backward compatibility
        logger.system_info(f"Session {self.current_session_id} is managed by database")
    
    def _load_latest_session(self, user_id: str) -> List[ConversationTurn]:
        """Load the latest session for a user from database"""
        try:
            # Try to get latest session from database
            latest_session_id = self.db_manager.get_latest_session(user_id)
            if latest_session_id:
                self.current_session_id = latest_session_id
                conversations = self.db_manager.get_history(user_id, latest_session_id)
                logger.system_info(f"Loaded session {latest_session_id} from database with {len(conversations)} conversations")
                return conversations
        except Exception as e:
            logger.system_error(f"Failed to load session from database: {e}")
        
        # Fallback to JSON files if database fails
        if not os.path.exists(self.session_dir):
            return []
        
        # Find all session files for this user
        user_sessions = []
        for filename in os.listdir(self.session_dir):
            if filename.startswith(f"{user_id}_") and filename.endswith('.json'):
                session_file = os.path.join(self.session_dir, filename)
                try:
                    with open(session_file, 'r', encoding='utf-8') as f:
                        session_data = json.load(f)
                        user_sessions.append((session_data['created_at'], session_file, session_data))
                except (json.JSONDecodeError, KeyError):
                    continue
        
        if not user_sessions:
            return []
        
        # Sort by creation time and get the latest
        user_sessions.sort(key=lambda x: x[0], reverse=True)
        latest_session_data = user_sessions[0][2]
        
        # Load conversation history
        conversations = []
        for conv_data in latest_session_data.get('conversation_history', []):
            # Handle both old and new format
            if 'user_question' in conv_data:
                # Old format - convert to new format
                conv_data['user_message'] = conv_data.pop('user_question')
                conv_data['assistant_response'] = conv_data.pop('agent_response')
                conv_data['metadata'] = {
                    'tools_used': conv_data.pop('tools_used', []),
                    'tool_results': conv_data.pop('tool_results', [])
                }
            conversations.append(ConversationTurn(**conv_data))
        
        return conversations
    
    def clear_session(self):
        """Clear current session"""
        self.conversation_history = []
        self.current_session_id = None
        logger.system_info("Session cleared")