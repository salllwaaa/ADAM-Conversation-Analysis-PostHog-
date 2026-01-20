"""
Migration script to add client_app column to conversations table
"""

import sqlite3
import os

# Database path
DB_PATH = os.path.join('database', 'adam_conversations.db')

def migrate():
    """Add client_app column to conversations table"""
    print("Starting migration...")
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Check if column already exists
        cursor.execute("PRAGMA table_info(conversations)")
        columns = [row[1] for row in cursor.fetchall()]
        
        if 'client_app' in columns:
            print("[OK] Column 'client_app' already exists in conversations table")
        else:
            # Add the column
            cursor.execute("""
                ALTER TABLE conversations 
                ADD COLUMN client_app TEXT
            """)
            conn.commit()
            print("[OK] Added 'client_app' column to conversations table")
        
        conn.close()
        print("\nMigration completed successfully!")
        
    except Exception as e:
        print(f"[ERROR] Migration failed: {str(e)}")
        return 1
    
    return 0

if __name__ == '__main__':
    exit(migrate())

