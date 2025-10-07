-- PostgreSQL Database Schema for Lumir Agentic Conversation History
-- This schema replaces the JSON file storage system

-- Create database (run this manually if needed)
-- CREATE DATABASE lumir_agentic;

-- Sessions table to store session information
CREATE TABLE IF NOT EXISTS sessions (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) UNIQUE NOT NULL,
    user_id VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Conversations table to store individual conversation turns
CREATE TABLE IF NOT EXISTS conversations (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    user_id VARCHAR(255) NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    user_question TEXT NOT NULL,
    agent_response TEXT NOT NULL,
    tools_used JSONB DEFAULT '[]'::jsonb,
    tool_results JSONB DEFAULT '[]'::jsonb,
    conversation_order INTEGER NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

-- Indexes for better performance
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_session_id ON sessions(session_id);
CREATE INDEX IF NOT EXISTS idx_sessions_created_at ON sessions(created_at);

CREATE INDEX IF NOT EXISTS idx_conversations_session_id ON conversations(session_id);
CREATE INDEX IF NOT EXISTS idx_conversations_user_id ON conversations(user_id);
CREATE INDEX IF NOT EXISTS idx_conversations_timestamp ON conversations(timestamp);
CREATE INDEX IF NOT EXISTS idx_conversations_order ON conversations(conversation_order);

-- Function to update last_updated timestamp
CREATE OR REPLACE FUNCTION update_session_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE sessions 
    SET last_updated = CURRENT_TIMESTAMP 
    WHERE session_id = NEW.session_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to automatically update session timestamp when conversation is added
CREATE TRIGGER update_session_on_conversation
    AFTER INSERT ON conversations
    FOR EACH ROW
    EXECUTE FUNCTION update_session_timestamp();

-- Function to clean up old sessions (optional, for maintenance)
CREATE OR REPLACE FUNCTION cleanup_old_sessions(days_old INTEGER DEFAULT 30)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM sessions 
    WHERE last_updated < CURRENT_TIMESTAMP - INTERVAL '1 day' * days_old;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- View for easy conversation history retrieval
CREATE OR REPLACE VIEW conversation_history AS
SELECT 
    s.session_id,
    s.user_id,
    s.created_at as session_created,
    s.last_updated as session_updated,
    c.id as conversation_id,
    c.timestamp,
    c.user_question,
    c.agent_response,
    c.tools_used,
    c.tool_results,
    c.conversation_order
FROM sessions s
LEFT JOIN conversations c ON s.session_id = c.session_id
ORDER BY s.session_id, c.conversation_order;