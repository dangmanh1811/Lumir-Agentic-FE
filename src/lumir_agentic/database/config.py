"""
Database configuration for PostgreSQL connection
"""

import os
from typing import Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


@dataclass
class DatabaseConfig:
    """Database configuration class"""
    host: str
    port: int
    database: str
    username: str
    password: str
    ssl_mode: str = "prefer"
    pool_size: int = 5
    max_overflow: int = 10
    pool_timeout: int = 30
    pool_recycle: int = 3600
    
    @property
    def connection_url(self) -> str:
        """Get PostgreSQL connection URL"""
        return (
            f"postgresql://{self.username}:{self.password}@"
            f"{self.host}:{self.port}/{self.database}?sslmode={self.ssl_mode}"
        )
    
    @property
    def async_connection_url(self) -> str:
        """Get async PostgreSQL connection URL"""
        return (
            f"postgresql+asyncpg://{self.username}:{self.password}@"
            f"{self.host}:{self.port}/{self.database}?sslmode={self.ssl_mode}"
        )


def get_database_config() -> DatabaseConfig:
    """
    Get database configuration from environment variables
    
    Required environment variables:
    - DB_HOST: Database host (default: localhost)
    - DB_PORT: Database port (default: 5432)
    - DB_NAME: Database name (default: lumir_agentic)
    - DB_USER: Database username
    - DB_PASSWORD: Database password
    - DB_SSL_MODE: SSL mode (default: prefer)
    """
    
    # Check for required environment variables
    required_vars = ["DB_USER", "DB_PASSWORD"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        raise ValueError(
            f"Required database environment variables missing: {', '.join(missing_vars)}\n"
            f"Please set these variables in your .env file:\n"
            f"DB_HOST=localhost\n"
            f"DB_PORT=5432\n"
            f"DB_NAME=lumir_agentic\n"
            f"DB_USER=your_username\n"
            f"DB_PASSWORD=your_password\n"
            f"DB_SSL_MODE=prefer"
        )
    
    return DatabaseConfig(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "lumir_agentic"),
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        ssl_mode=os.getenv("DB_SSL_MODE", "prefer"),
        pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
        max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10")),
        pool_timeout=int(os.getenv("DB_POOL_TIMEOUT", "30")),
        pool_recycle=int(os.getenv("DB_POOL_RECYCLE", "3600"))
    )


def validate_database_config(config: DatabaseConfig) -> bool:
    """
    Validate database configuration
    
    Args:
        config: Database configuration to validate
        
    Returns:
        True if configuration is valid, False otherwise
    """
    try:
        # Basic validation
        if not config.host or not config.database or not config.username:
            return False
        
        if config.port <= 0 or config.port > 65535:
            return False
        
        if config.pool_size <= 0 or config.max_overflow < 0:
            return False
        
        return True
    except Exception:
        return False