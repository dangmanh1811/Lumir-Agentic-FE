"""
Database connection manager for PostgreSQL
"""

import psycopg2
import psycopg2.pool
from contextlib import contextmanager
from typing import Optional, Generator, Any, Dict, List
import threading
from ..utils.logger import logger
from .config import DatabaseConfig, get_database_config


class DatabaseConnection:
    """PostgreSQL database connection manager with connection pooling"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        """Singleton pattern for database connection"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(DatabaseConnection, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize database connection manager"""
        if hasattr(self, '_initialized'):
            return
        
        self._initialized = True
        self.config: Optional[DatabaseConfig] = None
        self.pool: Optional[psycopg2.pool.ThreadedConnectionPool] = None
        self._setup_connection()
    
    def _setup_connection(self):
        """Setup database connection pool"""
        try:
            self.config = get_database_config()
            logger.config_loaded(f"Database config loaded for {self.config.host}:{self.config.port}")
            
            # Create connection pool
            self.pool = psycopg2.pool.ThreadedConnectionPool(
                minconn=1,
                maxconn=self.config.pool_size + self.config.max_overflow,
                host=self.config.host,
                port=self.config.port,
                database=self.config.database,
                user=self.config.username,
                password=self.config.password,
                sslmode=self.config.ssl_mode
            )
            
            logger.system_info("Database connection pool created successfully")
            
            # Test connection
            self._test_connection()
            
        except Exception as e:
            logger.system_error(f"Failed to setup database connection: {e}")
            raise
    
    def _test_connection(self):
        """Test database connection"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    result = cursor.fetchone()
                    if result[0] == 1:
                        logger.system_info("Database connection test successful")
                    else:
                        raise Exception("Database connection test failed")
        except Exception as e:
            logger.system_error(f"Database connection test failed: {e}")
            raise
    
    @contextmanager
    def get_connection(self) -> Generator[psycopg2.extensions.connection, None, None]:
        """
        Get database connection from pool
        
        Yields:
            Database connection
        """
        if not self.pool:
            raise Exception("Database connection pool not initialized")
        
        conn = None
        try:
            conn = self.pool.getconn()
            if conn:
                yield conn
            else:
                raise Exception("Failed to get connection from pool")
        except Exception as e:
            if conn:
                conn.rollback()
            logger.system_error(f"Database connection error: {e}")
            raise
        finally:
            if conn:
                self.pool.putconn(conn)
    
    def execute_query(self, query: str, params: tuple = None, fetch: bool = False) -> Optional[List[tuple]]:
        """
        Execute SQL query
        
        Args:
            query: SQL query to execute
            params: Query parameters
            fetch: Whether to fetch results
            
        Returns:
            Query results if fetch=True, None otherwise
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, params)
                    
                    if fetch:
                        return cursor.fetchall()
                    else:
                        conn.commit()
                        return None
                        
        except Exception as e:
            logger.system_error(f"Query execution failed: {e}", f"Query: {query}")
            raise
    
    def execute_query_dict(self, query: str, params: tuple = None, fetch: bool = False) -> Optional[List[Dict[str, Any]]]:
        """
        Execute SQL query and return results as dictionaries
        
        Args:
            query: SQL query to execute
            params: Query parameters
            fetch: Whether to fetch results
            
        Returns:
            Query results as list of dictionaries if fetch=True, None otherwise
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute(query, params)
                    
                    if fetch:
                        return [dict(row) for row in cursor.fetchall()]
                    else:
                        conn.commit()
                        return None
                        
        except Exception as e:
            logger.system_error(f"Query execution failed: {e}", f"Query: {query}")
            raise
    
    def execute_script(self, script_path: str):
        """
        Execute SQL script file
        
        Args:
            script_path: Path to SQL script file
        """
        try:
            with open(script_path, 'r', encoding='utf-8') as f:
                script = f.read()
            
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(script)
                    conn.commit()
            
            logger.system_info(f"SQL script executed successfully: {script_path}")
            
        except Exception as e:
            logger.system_error(f"Failed to execute SQL script: {e}", f"Script: {script_path}")
            raise
    
    def close_pool(self):
        """Close database connection pool"""
        if self.pool:
            self.pool.closeall()
            self.pool = None
            logger.system_info("Database connection pool closed")
    
    def __del__(self):
        """Cleanup when object is destroyed"""
        self.close_pool()


# Import psycopg2.extras for RealDictCursor
import psycopg2.extras

# Global database connection instance
# Initialize database connection (may fail if DB not available)
try:
    db = DatabaseConnection()
except Exception as e:
    import warnings
    warnings.warn(f"Database connection failed: {e}. Running without database support.")
    db = None