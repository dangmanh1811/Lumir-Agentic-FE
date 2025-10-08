"""
Database manager for conversation history and session management
"""

import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from dataclasses import asdict

from .connection import db
import warnings
from ..utils.logger import logger
from ..utils.session_manager import ConversationTurn


class DatabaseManager:
    """Manages conversation history and sessions in PostgreSQL"""
    
    def __init__(self):
        self.db = db
        if self.db is None:
            warnings.warn("Database is not available. DatabaseManager will have limited functionality.")
    
    def create_session_id(self, user_id: str) -> str:
        """
        Create a new session ID and insert into database
        
        Args:
            user_id: User identifier
            
        Returns:
            New session ID
        """
        try:
            session_id = str(uuid.uuid4())
            created_at = datetime.now()
            
            query = """
                INSERT INTO sessions (session_id, user_id, created_at, last_updated)
                VALUES (%s, %s, %s, %s)
            """
            
            self.db.execute_query(
                query, 
                (session_id, user_id, created_at, created_at)
            )
            
            logger.system_info(f"Created new session: {session_id} for user: {user_id}")
            return session_id
            
        except Exception as e:
            logger.system_error(f"Failed to create session: {e}")
            raise
    
    def save_conversation(self, user_id: str, session_id: str, conversation: ConversationTurn) -> None:
        """
        Save a conversation turn to database
        
        Args:
            user_id: User identifier
            session_id: Session identifier
            conversation: Conversation turn to save
        """
        try:
            # Update session last_updated
            self._update_session_timestamp(session_id)
            
            # Insert conversation
            query = """
                INSERT INTO conversations (
                    session_id, user_id, user_question, agent_response, 
                    timestamp, tools_used, tool_results, conversation_order
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            # Extract tools_used and tool_results from metadata
            import json
            tools_used_json = '[]'
            tool_results_json = '[]'
            
            if hasattr(conversation, 'metadata') and conversation.metadata:
                tools_used_json = json.dumps(conversation.metadata.get('tools_used', []))
                tool_results_json = json.dumps(conversation.metadata.get('tool_results', []))
            
            # Get conversation order (count of existing conversations + 1)
            count_query = "SELECT COUNT(*) FROM conversations WHERE session_id = %s"
            count_result = self.db.execute_query_dict(count_query, (session_id,), fetch=True)
            conversation_order = count_result[0]['count'] + 1 if count_result else 1
            
            self.db.execute_query(
                query,
                (
                    session_id,
                    user_id,
                    conversation.user_message,
                    conversation.assistant_response,
                    conversation.timestamp,
                    tools_used_json,
                    tool_results_json,
                    conversation_order
                )
            )
            
            logger.system_info(f"Saved conversation for session: {session_id}")
            
        except Exception as e:
            logger.system_error(f"Failed to save conversation: {e}")
            raise
    
    def get_history(self, user_id: str, session_id: str, limit: Optional[int] = None) -> List[ConversationTurn]:
        """
        Get conversation history for a session
        
        Args:
            user_id: User identifier
            session_id: Session identifier
            limit: Maximum number of conversations to return
            
        Returns:
            List of conversation turns
        """
        try:
            query = """
                SELECT user_question, agent_response, timestamp, tools_used, tool_results
                FROM conversations
                WHERE session_id = %s AND user_id = %s
                ORDER BY conversation_order ASC
            """
            
            params = (session_id, user_id)
            
            if limit:
                query += " LIMIT %s"
                params = params + (limit,)
            
            results = self.db.execute_query_dict(query, params, fetch=True)
            
            conversations = []
            for row in results:
                # Parse tools_used and tool_results into metadata
                metadata = {}
                if row['tools_used']:
                    # Handle both JSON string and already parsed data
                    if isinstance(row['tools_used'], str):
                        import json
                        metadata['tools_used'] = json.loads(row['tools_used'])
                    else:
                        metadata['tools_used'] = row['tools_used']
                if row['tool_results']:
                    # Handle both JSON string and already parsed data
                    if isinstance(row['tool_results'], str):
                        import json
                        metadata['tool_results'] = json.loads(row['tool_results'])
                    else:
                        metadata['tool_results'] = row['tool_results']
                
                conversation = ConversationTurn(
                    user_message=row['user_question'],
                    assistant_response=row['agent_response'],
                    timestamp=row['timestamp'],
                    metadata=metadata if metadata else None
                )
                conversations.append(conversation)
            
            logger.system_info(f"Retrieved {len(conversations)} conversations for session: {session_id}")
            return conversations
            
        except Exception as e:
            logger.system_error(f"Failed to get conversation history: {e}")
            raise
    
    def get_latest_session(self, user_id: str) -> Optional[str]:
        """
        Get the latest session ID for a user
        
        Args:
            user_id: User identifier
            
        Returns:
            Latest session ID or None if no sessions exist
        """
        try:
            query = """
                SELECT session_id
                FROM sessions
                WHERE user_id = %s
                ORDER BY last_updated DESC
                LIMIT 1
            """
            
            results = self.db.execute_query_dict(query, (user_id,), fetch=True)
            
            if results:
                session_id = results[0]['session_id']
                logger.system_info(f"Found latest session: {session_id} for user: {user_id}")
                return session_id
            else:
                logger.system_info(f"No sessions found for user: {user_id}")
                return None
                
        except Exception as e:
            logger.system_error(f"Failed to get latest session: {e}")
            raise
    
    def delete_session(self, user_id: str, session_id: str) -> bool:
        """
        Delete a session and all its conversations
        
        Args:
            user_id: User identifier
            session_id: Session identifier
            
        Returns:
            True if session was deleted, False if not found
        """
        try:
            # First delete conversations
            delete_conversations_query = """
                DELETE FROM conversations
                WHERE session_id = %s AND user_id = %s
            """
            
            self.db.execute_query(delete_conversations_query, (session_id, user_id))
            
            # Then delete session
            delete_session_query = """
                DELETE FROM sessions
                WHERE session_id = %s AND user_id = %s
            """
            
            result = self.db.execute_query(delete_session_query, (session_id, user_id))
            
            # Check if session was actually deleted
            if result and "DELETE 1" in result:
                logger.system_info(f"Deleted session: {session_id} for user: {user_id}")
                return True
            else:
                logger.system_info(f"Session not found: {session_id} for user: {user_id}")
                return False
                
        except Exception as e:
            logger.system_error(f"Failed to delete session: {e}")
            raise
    
    def get_user_sessions(self, user_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get all sessions for a user
        
        Args:
            user_id: User identifier
            limit: Maximum number of sessions to return
            
        Returns:
            List of session information
        """
        try:
            query = """
                SELECT session_id, created_at, last_updated,
                       (SELECT COUNT(*) FROM conversations WHERE conversations.session_id = sessions.session_id) as conversation_count
                FROM sessions
                WHERE user_id = %s
                ORDER BY last_updated DESC
            """
            
            params = (user_id,)
            
            if limit:
                query += " LIMIT %s"
                params = params + (limit,)
            
            results = self.db.execute_query_dict(query, params, fetch=True)
            
            logger.system_info(f"Retrieved {len(results)} sessions for user: {user_id}")
            return results
            
        except Exception as e:
            logger.system_error(f"Failed to get user sessions: {e}")
            raise
    
    def _update_session_timestamp(self, session_id: str) -> None:
        """
        Update session's last_updated timestamp
        
        Args:
            session_id: Session identifier
        """
        try:
            query = """
                UPDATE sessions
                SET last_updated = %s
                WHERE session_id = %s
            """
            
            self.db.execute_query(query, (datetime.now(), session_id))
            
        except Exception as e:
            logger.system_error(f"Failed to update session timestamp: {e}")
            raise


# Global database manager instance
db_manager = DatabaseManager()