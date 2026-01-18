"""
Database Manager for SQLite connections
Handles database connections and transaction management
"""

import os
import sys
import sqlite3
from typing import Optional
from contextlib import contextmanager

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def dict_factory(cursor, row):
    """Convert SQLite row to dictionary"""
    fields = [column[0] for column in cursor.description]
    return {key: value for key, value in zip(fields, row)}


class DatabaseManager:
    """Manages SQLite database connections"""
    
    _instance = None
    _db_path = None
    
    def __new__(cls):
        """Singleton pattern to ensure single connection"""
        if cls._instance is None:
            cls._instance = super(DatabaseManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize database path if not already initialized"""
        if self._db_path is None:
            self._initialize_db()
    
    def _initialize_db(self):
        """Set up database path"""
        try:
            # Get database path from environment or use default
            db_dir = os.getenv('DB_DIR', 'database')
            db_name = os.getenv('DB_NAME', 'adam_conversations.db')
            
            # Ensure database directory exists
            if not os.path.isabs(db_dir):
                # Relative to project root
                project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                db_dir = os.path.join(project_root, db_dir)
            
            os.makedirs(db_dir, exist_ok=True)
            
            self._db_path = os.path.join(db_dir, db_name)
            
            print(f"[DB] Using SQLite database at {self._db_path}")
            
        except Exception as e:
            print(f"[DB ERROR] Failed to initialize database: {e}")
            raise
    
    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections
        Usage:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM table")
        """
        conn = None
        try:
            conn = sqlite3.connect(self._db_path)
            conn.row_factory = dict_factory
            yield conn
            conn.commit()
        except Exception as e:
            if conn:
                conn.rollback()
            raise
        finally:
            if conn:
                conn.close()
    
    @contextmanager
    def get_cursor(self, dict_cursor=True):
        """
        Context manager for database cursors
        Usage:
            with db.get_cursor() as cursor:
                cursor.execute("SELECT * FROM table")
                results = cursor.fetchall()
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                yield cursor
            finally:
                cursor.close()
    
    def execute_query(self, query: str, params: tuple = None, fetch: bool = True):
        """
        Execute a single query and return results
        
        Args:
            query: SQL query string
            params: Query parameters (optional)
            fetch: Whether to fetch results (False for INSERT/UPDATE/DELETE)
        
        Returns:
            List of dictionaries if fetch=True, else None
        """
        with self.get_cursor() as cursor:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            if fetch:
                return cursor.fetchall()
            return None
    
    def execute_many(self, query: str, params_list: list):
        """
        Execute same query with multiple parameter sets
        Useful for bulk inserts
        
        Args:
            query: SQL query string
            params_list: List of parameter tuples
        """
        with self.get_cursor() as cursor:
            cursor.executemany(query, params_list)
    
    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            result = self.execute_query("SELECT 1 as test")
            return result[0]['test'] == 1
        except Exception as e:
            print(f"[DB ERROR] Connection test failed: {e}")
            return False
    
    def initialize_schema(self, schema_path: str = None):
        """
        Initialize database schema from SQL file
        
        Args:
            schema_path: Path to schema_sqlite.sql file
        """
        if schema_path is None:
            schema_path = os.path.join(
                os.path.dirname(__file__),
                'schema_sqlite.sql'
            )
        
        if not os.path.exists(schema_path):
            print(f"[DB ERROR] Schema file not found: {schema_path}")
            return False
        
        try:
            with open(schema_path, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.executescript(schema_sql)
                conn.commit()
            
            print(f"[DB] Schema initialized successfully from {schema_path}")
            return True
            
        except Exception as e:
            print(f"[DB ERROR] Failed to initialize schema: {e}")
            return False
    
    def close(self):
        """Close database (SQLite closes per connection)"""
        print("[DB] Database closed")
    
    def get_table_stats(self) -> dict:
        """Get row counts for all tables"""
        tables = ['conversations', 'evaluations', 'conversion_events', 'lead_analysis', 'processing_metadata']
        stats = {}
        
        for table in tables:
            try:
                result = self.execute_query(f"SELECT COUNT(*) as count FROM {table}")
                stats[table] = result[0]['count']
            except:
                stats[table] = 0
        
        return stats


# Create global instance
_db_manager = None

def get_db() -> DatabaseManager:
    """Get global database manager instance"""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager


if __name__ == "__main__":
    # Test the database manager
    print("Testing Database Manager...")
    
    db = get_db()
    
    # Test connection
    if db.test_connection():
        print("[OK] Database connection successful")
    else:
        print("[FAIL] Database connection failed")
        sys.exit(1)
    
    # Initialize schema
    if db.initialize_schema():
        print("[OK] Schema initialized")
    else:
        print("[FAIL] Schema initialization failed")
    
    # Get table stats
    stats = db.get_table_stats()
    print("\nTable Statistics:")
    for table, count in stats.items():
        print(f"  {table}: {count} rows")

