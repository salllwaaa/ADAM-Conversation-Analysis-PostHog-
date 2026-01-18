"""
Test database connection and setup
Run this script to verify your database is working correctly
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_manager import get_db
from config.settings import USE_DATABASE, DB_DIR, DB_NAME


def test_connection():
    """Test database connection"""
    print("=" * 60)
    print("Database Connection Test (SQLite)")
    print("=" * 60)
    print("")
    
    # Check configuration
    print(f"USE_DATABASE: {USE_DATABASE}")
    print(f"DB_DIR: {DB_DIR}")
    print(f"DB_NAME: {DB_NAME}")
    print("")
    
    if not USE_DATABASE:
        print("[WARNING] Database is disabled in configuration")
        print("Set USE_DATABASE=true in your .env file or environment")
        return False
    
    # Test connection
    print("[1/4] Testing database connection...")
    try:
        db = get_db()
        if db.test_connection():
            print("    [OK] Connection successful")
        else:
            print("    [ERROR] Connection failed")
            return False
    except Exception as e:
        print(f"    [ERROR] Connection error: {e}")
        print("")
        print("Troubleshooting:")
        print("  1. Make sure the database directory exists")
        print("  2. Check write permissions")
        print("  3. Run this script again")
        return False
    
    # Check if schema is initialized
    print("")
    print("[2/4] Checking database schema...")
    try:
        stats = db.get_table_stats()
        if stats:
            print("    [OK] Schema is initialized")
            print("")
            print("    Table Statistics:")
            for table, count in stats.items():
                print(f"      - {table}: {count} rows")
        else:
            print("    [WARNING] Schema might not be initialized")
            print("    Run: python database/db_manager.py")
            return False
    except Exception as e:
        print(f"    [ERROR] Schema check failed: {e}")
        print("")
        print("To initialize schema:")
        print("  python database/db_manager.py")
        return False
    
    # Test write operation
    print("")
    print("[3/4] Testing write operation...")
    try:
        from database.repositories import ProcessingMetadataRepository
        from datetime import datetime
        
        repo = ProcessingMetadataRepository()
        test_phone = "test_connection_999"
        
        success = repo.update_processed(test_phone, datetime.now(), 0)
        
        if success:
            print("    [OK] Write operation successful")
            
            # Clean up test data
            db.execute_query(
                "DELETE FROM processing_metadata WHERE phone = ?",
                (test_phone,),
                fetch=False
            )
        else:
            print("    [ERROR] Write operation failed")
            return False
    except Exception as e:
        print(f"    [ERROR] Write test failed: {e}")
        return False
    
    # Test repositories
    print("")
    print("[4/4] Testing repositories...")
    try:
        from database import (
            ConversationRepository,
            EvaluationRepository,
            ConversionEventRepository,
            LeadAnalysisRepository
        )
        
        repos = [
            ConversationRepository(),
            EvaluationRepository(),
            ConversionEventRepository(),
            LeadAnalysisRepository()
        ]
        
        print("    [OK] All repositories initialized successfully")
    except Exception as e:
        print(f"    [ERROR] Repository initialization failed: {e}")
        return False
    
    # Success
    print("")
    print("=" * 60)
    print("[SUCCESS] ALL TESTS PASSED")
    print("=" * 60)
    print("")
    print("Your SQLite database is ready to use!")
    print("")
    print("Next steps:")
    print("  1. Run your analyzer: python main.py")
    print("  2. Database file: database\\adam_conversations.db")
    print("  3. View with: DB Browser for SQLite (https://sqlitebrowser.org/)")
    print("")
    print("Benefits:")
    print("  [OK] No Docker needed")
    print("  [OK] Saves 80-95% of tokens on subsequent runs")
    print("  [OK] Automatic incremental processing")
    print("")
    
    return True


if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)

