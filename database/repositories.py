"""
Repository classes for database operations
Each repository handles CRUD operations for a specific table
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
import json

from .db_manager import get_db


class ConversationRepository:
    """Handles operations for conversations table"""
    
    def __init__(self):
        self.db = get_db()
    
    def insert_many(self, conversations: List[Dict[str, Any]]) -> int:
        """
        Insert multiple conversation records
        
        Args:
            conversations: List of dicts with keys: phone, user_message, adam_reply, client_app, timestamp
        
        Returns:
            Number of records inserted
        """
        if not conversations:
            return 0
        
        query = """
            INSERT INTO conversations (phone, user_message, adam_reply, client_app, timestamp)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(phone, timestamp, user_message) 
            DO UPDATE SET client_app = excluded.client_app
        """
        
        params_list = [
            (
                conv['phone'],
                conv.get('user_message'),
                conv.get('adam_reply'),
                conv.get('client_app'),
                conv['timestamp']
            )
            for conv in conversations
        ]
        
        try:
            self.db.execute_many(query, params_list)
            return len(params_list)
        except Exception as e:
            print(f"[DB ERROR] Failed to insert conversations: {e}")
            return 0
    
    def get_by_phone(self, phone: str, start_date: datetime = None) -> List[Dict]:
        """Get all conversations for a specific phone number"""
        query = """
            SELECT phone, user_message, adam_reply, client_app, timestamp
            FROM conversations
            WHERE phone = ?
        """
        params = [phone]
        
        if start_date:
            query += " AND timestamp >= ?"
            # Convert datetime to string for SQLite
            params.append(start_date.isoformat() if hasattr(start_date, 'isoformat') else str(start_date))
        
        query += " ORDER BY timestamp ASC"
        
        return self.db.execute_query(query, tuple(params))
    
    def get_new_conversations(self, since_timestamp: datetime = None) -> List[Dict]:
        """Get all conversations since a specific timestamp"""
        if since_timestamp:
            query = """
                SELECT DISTINCT phone
                FROM conversations
                WHERE timestamp > ?
                ORDER BY phone
            """
            timestamp_str = since_timestamp.isoformat() if hasattr(since_timestamp, 'isoformat') else str(since_timestamp)
            return self.db.execute_query(query, (timestamp_str,))
        else:
            query = """
                SELECT DISTINCT phone
                FROM conversations
                ORDER BY phone
            """
            return self.db.execute_query(query)
    
    def get_phones_with_new_messages(self) -> List[str]:
        """
        Get list of phone numbers that have messages not yet in lead_analysis
        or have new messages since last processing
        """
        query = """
            SELECT DISTINCT c.phone
            FROM conversations c
            LEFT JOIN processing_metadata pm ON c.phone = pm.phone
            WHERE pm.phone IS NULL 
               OR datetime(REPLACE(c.timestamp, 'Z', '+00:00')) > datetime(pm.last_processed_timestamp)
            ORDER BY c.phone
        """
        results = self.db.execute_query(query)
        return [r['phone'] for r in results]


class EvaluationRepository:
    """Handles operations for evaluations table"""
    
    def __init__(self):
        self.db = get_db()
    
    def insert_many(self, evaluations: List[Dict[str, Any]]) -> int:
        """Insert multiple evaluation records"""
        if not evaluations:
            return 0
        
        query = """
            INSERT OR IGNORE INTO evaluations (phone, helpfulness, relevance, accuracy, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """
        
        params_list = [
            (
                eval['phone'],
                eval.get('helpfulness'),
                eval.get('relevance'),
                eval.get('accuracy'),
                eval['timestamp']
            )
            for eval in evaluations
        ]
        
        try:
            self.db.execute_many(query, params_list)
            return len(params_list)
        except Exception as e:
            print(f"[DB ERROR] Failed to insert evaluations: {e}")
            return 0
    
    def get_by_phone(self, phone: str) -> List[Dict]:
        """Get all evaluations for a specific phone number"""
        query = """
            SELECT phone, helpfulness, relevance, accuracy, timestamp
            FROM evaluations
            WHERE phone = ?
            ORDER BY timestamp ASC
        """
        return self.db.execute_query(query, (phone,))


class ConversionEventRepository:
    """Handles operations for conversion_events table"""
    
    def __init__(self):
        self.db = get_db()
    
    def insert_many(self, events: List[Dict[str, Any]]) -> int:
        """Insert multiple conversion event records"""
        if not events:
            return 0
        
        query = """
            INSERT OR IGNORE INTO conversion_events (phone, event_type, timestamp)
            VALUES (?, ?, ?)
        """
        
        params_list = [
            (
                event['phone'],
                event['event'],  # Note: 'event' from PostHog becomes 'event_type' in DB
                event['timestamp']
            )
            for event in events
        ]
        
        try:
            self.db.execute_many(query, params_list)
            return len(params_list)
        except Exception as e:
            print(f"[DB ERROR] Failed to insert conversion events: {e}")
            return 0
    
    def get_by_phone(self, phone: str) -> List[Dict]:
        """Get all conversion events for a specific phone number"""
        query = """
            SELECT phone, event_type, timestamp
            FROM conversion_events
            WHERE phone = ?
            ORDER BY timestamp ASC
        """
        return self.db.execute_query(query, (phone,))


class LeadAnalysisRepository:
    """Handles operations for lead_analysis table"""
    
    def __init__(self):
        self.db = get_db()
    
    def upsert(self, analysis: Dict[str, Any]) -> bool:
        """
        Insert or update lead analysis record
        
        Args:
            analysis: Dict with keys matching lead_analysis columns
        """
        query = """
            INSERT OR REPLACE INTO lead_analysis (
                phone, insights, 
                score_engagement, score_specificity, score_budget, 
                score_location, score_visit, score_recency, score_conversion,
                score_total, stage, priority,
                message_count, first_message_at, last_message_at,
                updated_at
            ) VALUES (
                ?, ?,
                ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?,
                ?, ?, ?,
                CURRENT_TIMESTAMP
            )
        """
        
        # Convert insights to JSON string if it's a dict
        insights_json = json.dumps(analysis.get('insights', {})) if analysis.get('insights') else None
        
        # Convert datetime objects to ISO format strings for SQLite
        first_msg = analysis.get('first_message_at')
        last_msg = analysis.get('last_message_at')
        
        params = (
            analysis['phone'],
            insights_json,
            analysis.get('score_engagement', 0),
            analysis.get('score_specificity', 0),
            analysis.get('score_budget', 0),
            analysis.get('score_location', 0),
            analysis.get('score_visit', 0),
            analysis.get('score_recency', 0),
            analysis.get('score_conversion', 0),
            analysis.get('score_total', 0),
            analysis.get('stage', 'COLD'),
            analysis.get('priority', 4),
            analysis.get('message_count', 0),
            first_msg.isoformat() if hasattr(first_msg, 'isoformat') else first_msg,
            last_msg.isoformat() if hasattr(last_msg, 'isoformat') else last_msg
        )
        
        try:
            self.db.execute_query(query, params, fetch=False)
            return True
        except Exception as e:
            print(f"[DB ERROR] Failed to upsert lead analysis: {e}")
            return False
    
    def get_by_phone(self, phone: str) -> Optional[Dict]:
        """Get lead analysis for a specific phone number"""
        query = """
            SELECT phone, insights, 
                   score_engagement, score_specificity, score_budget,
                   score_location, score_visit, score_recency, score_conversion,
                   score_total, stage, priority,
                   message_count, first_message_at, last_message_at,
                   processed_at, updated_at
            FROM lead_analysis
            WHERE phone = ?
        """
        results = self.db.execute_query(query, (phone,))
        
        if results:
            result = results[0]
            # Parse JSON insights
            if result.get('insights'):
                result['insights'] = json.loads(result['insights']) if isinstance(result['insights'], str) else result['insights']
            return result
        return None
    
    def get_all(self) -> List[Dict]:
        """Get all lead analysis records"""
        query = """
            SELECT phone, insights,
                   score_engagement, score_specificity, score_budget,
                   score_location, score_visit, score_recency, score_conversion,
                   score_total, stage, priority,
                   message_count, first_message_at, last_message_at,
                   processed_at, updated_at
            FROM lead_analysis
            ORDER BY score_total DESC
        """
        results = self.db.execute_query(query)
        
        # Parse JSON insights for each result
        for result in results:
            if result.get('insights'):
                result['insights'] = json.loads(result['insights']) if isinstance(result['insights'], str) else result['insights']
        
        return results
    
    def get_by_stage(self, stage: str) -> List[Dict]:
        """Get all leads in a specific stage"""
        query = """
            SELECT phone, insights,
                   score_total, stage, priority,
                   message_count, first_message_at, last_message_at
            FROM lead_analysis
            WHERE stage = ?
            ORDER BY score_total DESC
        """
        return self.db.execute_query(query, (stage,))


class ProcessingMetadataRepository:
    """Handles operations for processing_metadata table"""
    
    def __init__(self):
        self.db = get_db()
    
    def update_processed(self, phone: str, last_timestamp: datetime, message_count: int) -> bool:
        """
        Update processing metadata for a phone number
        
        Args:
            phone: Phone number
            last_timestamp: Timestamp of last processed message
            message_count: Total message count for this phone
        """
        query = """
            INSERT OR REPLACE INTO processing_metadata (phone, last_processed_timestamp, last_message_count, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        """
        
        try:
            timestamp_str = last_timestamp.isoformat() if hasattr(last_timestamp, 'isoformat') else str(last_timestamp)
            self.db.execute_query(query, (phone, timestamp_str, message_count), fetch=False)
            return True
        except Exception as e:
            print(f"[DB ERROR] Failed to update processing metadata: {e}")
            return False
    
    def get_last_processed(self, phone: str) -> Optional[datetime]:
        """Get the last processed timestamp for a phone number"""
        query = """
            SELECT last_processed_timestamp
            FROM processing_metadata
            WHERE phone = ?
        """
        results = self.db.execute_query(query, (phone,))
        
        if results:
            timestamp_str = results[0]['last_processed_timestamp']
            # Convert string back to datetime if needed
            if timestamp_str:
                from dateutil import parser as date_parser
                try:
                    return date_parser.parse(timestamp_str)
                except:
                    return None
        return None
    
    def get_all_metadata(self) -> List[Dict]:
        """Get all processing metadata"""
        query = """
            SELECT phone, last_processed_timestamp, last_message_count, updated_at
            FROM processing_metadata
            ORDER BY updated_at DESC
        """
        return self.db.execute_query(query)

