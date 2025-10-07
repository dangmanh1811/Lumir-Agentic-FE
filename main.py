import os
import argparse
import json
from dotenv import load_dotenv
from src.lumir_agentic.agent.graph import LumirAgent
from src.lumir_agentic.utils.logger import logger
from src.lumir_agentic.utils.session_manager import SessionManager
from src.lumir_agentic.database.manager import DatabaseManager

def load_config():
    """Load configuration from environment"""
    load_dotenv()
    
    config = {
        "model_name": os.getenv("MODEL_NAME"),
        "api_key": os.getenv("API_KEY"),
        "base_url": os.getenv("BASE_URL"),
        "temperature": float(os.getenv("TEMPERATURE")) if os.getenv("TEMPERATURE") else None
    }
    
    # Check for required environment variables
    required_vars = ["MODEL_NAME", "API_KEY", "BASE_URL", "TEMPERATURE"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        raise ValueError(f"Required environment variables missing: {', '.join(missing_vars)}")
    
    return config

def load_user_profile(profile_path: str = "examples/example_profile.json") -> dict:
    """Load user profile if exists"""
    if os.path.exists(profile_path):
        try:
            with open(profile_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️ Không thể load profile: {e}")
    return {}

def format_conversation_history(history: list) -> str:
    """Format conversation history for the agent"""
    if not history:
        return ""
    
    formatted = []
    for msg in history[-5:]:  # Chỉ lấy 5 tin nhắn gần nhất
        role = "👤 User" if msg.get("role") == "user" else "🤖 Lumir"
        formatted.append(f"{role}: {msg.get('content', '')}")
    
    return "\n".join(formatted)

def run_single_question(agent: LumirAgent, question: str, user_profile: dict, session_manager: SessionManager):
    """Run agent with a single question"""
    logger.user_question(question)
    
    # Get conversation history from session
    conversation_history = session_manager.get_formatted_history()
    
    response = agent.run(
        user_question=question,
        conversation_history=conversation_history,
        user_profile=user_profile
    )
    
    logger.agent_response(response)
    
    # Save conversation to session
    tools_used = getattr(agent, 'last_tools_used', [])
    tool_results = getattr(agent, 'last_tool_results', [])
    session_manager.add_conversation(question, response, tools_used, tool_results)

def run_interactive_mode(agent: LumirAgent, user_profile: dict, session_manager: SessionManager):
    """Run agent in interactive mode with conversation history"""
    print("\n🎯 Chế độ tương tác - Gõ 'exit' để thoát")
    print("=" * 50)
    
    # Show existing conversation history if any
    if session_manager.conversation_history:
        print(f"\nLoaded {len(session_manager.conversation_history)} past conversations")
    
    while True:
        try:
            user_input = input("\n👤 Bạn: ").strip()
            
            if user_input.lower() in ['exit', 'quit', 'thoát']:
                print("Goodbye!")
                break
            
            if not user_input:
                continue
            
            # Get conversation history from session
            conversation_history = session_manager.get_formatted_history()
            
            # Get response from agent
            response = agent.run(
                user_question=user_input,
                conversation_history=conversation_history,
                user_profile=user_profile
            )
            
            logger.agent_response(response)
            
            # Save conversation to session
            tools_used = getattr(agent, 'last_tools_used', [])
            tool_results = getattr(agent, 'last_tool_results', [])
            session_manager.add_conversation(user_input, response, tools_used, tool_results)
                
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            logger.error(f"Error: {e}")

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="Lumir Agent - Single Orchestrating Architecture")
    parser.add_argument("--question", "-q", type=str, help="Câu hỏi để hỏi agent")
    parser.add_argument("--interactive", "-i", action="store_true", help="Chạy ở chế độ tương tác")
    parser.add_argument("--profile", "-p", type=str, default="examples/example_profile.json", help="Đường dẫn đến file profile (mặc định: examples/example_profile.json)")
    parser.add_argument("--user-id", "-u", type=str, default="chaos", help="User ID cho session (mặc định: chaos)")
    parser.add_argument("--session-id", "-s", type=str, help="Session ID cụ thể để load session cũ (tùy chọn - nếu không có sẽ tạo session mới)")
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        config = load_config()
        logger.config_loaded("Configuration loaded successfully")
        
        # Load user profile
        user_profile = load_user_profile(args.profile)
        if user_profile:
            logger.session_loaded(user_profile.get('full_name', 'Unknown'))
        
        # Initialize database manager
        db_manager = DatabaseManager()
        
        # Initialize session manager with database
        session_manager = SessionManager(max_conversations=10, db_manager=db_manager)
        
        # Handle session creation/loading based on session_id argument
        if args.session_id:
            # Load specific session
            try:
                session_manager.current_session_id = args.session_id
                session_manager.current_user_id = args.user_id
                session_manager.conversation_history = db_manager.get_history(args.user_id, args.session_id)
                session_id = args.session_id
                logger.system_info(f"Loaded existing session: {session_id}")
            except Exception as e:
                logger.system_error(f"Failed to load session {args.session_id}: {e}")
                logger.system_info("Creating new session instead...")
                session_id = session_manager.start_session(args.user_id)
                logger.session_created(session_id)
        else:
            # Create new session (không load session cũ)
            session_id = db_manager.create_session_id(args.user_id)
            session_manager.current_session_id = session_id
            session_manager.current_user_id = args.user_id
            session_manager.conversation_history = []
            logger.session_created(session_id)
        
        # Initialize agent
        agent = LumirAgent(
            model_name=config["model_name"],
            api_key=config["api_key"],
            base_url=config["base_url"],
            temperature=config["temperature"]
        )
        logger.system_info("Lumir Agent initialized successfully")
        
        # Run based on mode
        if args.question:
            run_single_question(agent, args.question, user_profile, session_manager)
        else:
            # Default: run interactive mode
            run_interactive_mode(agent, user_profile, session_manager)
    
    except Exception as e:
        logger.error(f"Error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())