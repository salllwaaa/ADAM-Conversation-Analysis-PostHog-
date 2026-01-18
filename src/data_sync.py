"""
Data Synchronization Service
Handles incremental data fetching and storage from PostHog to Database
"""

import sys
import os
from datetime import datetime
from typing import Dict, List, Any, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import (
    ConversationRepository,
    EvaluationRepository,
    ConversionEventRepository,
    LeadAnalysisRepository,
    ProcessingMetadataRepository
)
from config.settings import USE_DATABASE
from src.phone_normalizer import normalize_phone


class DataSyncService:
    """
    Manages incremental data synchronization between PostHog and Database
    Ensures only new data is fetched and processed to save API calls and tokens
    """
    
    def __init__(self):
        self.conv_repo = ConversationRepository()
        self.eval_repo = EvaluationRepository()
        self.conv_event_repo = ConversionEventRepository()
        self.lead_repo = LeadAnalysisRepository()
        self.meta_repo = ProcessingMetadataRepository()
    
    def sync_raw_data(
        self,
        conversations_raw: List[Dict],
        evaluations_raw: List[Dict],
        conversion_events_raw: List[Dict]
    ) -> Tuple[int, int, int]:
        """
        Sync raw data from PostHog to database
        
        Args:
            conversations_raw: List of conversation dicts from PostHog
            evaluations_raw: List of evaluation dicts from PostHog
            conversion_events_raw: List of conversion event dicts from PostHog
        
        Returns:
            Tuple of (conversations_count, evaluations_count, events_count)
        """
        if not USE_DATABASE:
            return 0, 0, 0
        
        # Normalize phone numbers before storing
        for conv in conversations_raw:
            if 'phone' in conv:
                conv['phone'] = normalize_phone(conv['phone'])
        
        for eval in evaluations_raw:
            if 'phone' in eval:
                eval['phone'] = normalize_phone(eval['phone'])
        
        for event in conversion_events_raw:
            if 'phone' in event:
                event['phone'] = normalize_phone(event['phone'])
        
        # Store conversations
        conv_count = self.conv_repo.insert_many(conversations_raw)
        
        # Store evaluations
        eval_count = self.eval_repo.insert_many(evaluations_raw)
        
        # Store conversion events
        event_count = self.conv_event_repo.insert_many(conversion_events_raw)
        
        return conv_count, eval_count, event_count
    
    def get_phones_needing_processing(self) -> List[str]:
        """
        Get list of phone numbers that need processing
        Returns phones with new messages since last processing
        """
        if not USE_DATABASE:
            return []
        
        return self.conv_repo.get_phones_with_new_messages()
    
    def load_conversation_data_from_db(self, phone: str, start_date = None, end_date = None) -> Dict[str, Any]:
        """
        Load all data for a phone number from database
        Optionally filter by date range
        
        Args:
            phone: Phone number to load
            start_date: Optional start date (string or datetime) to filter messages
            end_date: Optional end date (string or datetime) to filter messages
        
        Returns a dict with conversations, evaluations, and conversion events
        """
        if not USE_DATABASE:
            return {}
        
        # Convert dates to strings if needed
        start_str = str(start_date)[:10] if start_date else None
        end_str = str(end_date)[:10] if end_date else None
        
        # Get all data for this phone
        conversations = self.conv_repo.get_by_phone(phone)
        evaluations = self.eval_repo.get_by_phone(phone)
        conversion_events = self.conv_event_repo.get_by_phone(phone)
        
        # Filter by date range if specified
        if start_str or end_str:
            if conversations:
                conversations = [
                    c for c in conversations
                    if self._is_in_date_range(c.get('timestamp', ''), start_str, end_str)
                ]
            
            if evaluations:
                evaluations = [
                    e for e in evaluations
                    if self._is_in_date_range(e.get('timestamp', ''), start_str, end_str)
                ]
            
            if conversion_events:
                conversion_events = [
                    ce for ce in conversion_events
                    if self._is_in_date_range(ce.get('timestamp', ''), start_str, end_str)
                ]
        
        return {
            'phone': phone,
            'conversations': conversations,
            'evaluations': evaluations,
            'conversion_events': conversion_events
        }
    
    def _is_in_date_range(self, timestamp: str, start_date: str = None, end_date: str = None) -> bool:
        """Check if a timestamp is within the specified date range"""
        if not timestamp:
            return False
        
        # Extract date portion (YYYY-MM-DD)
        msg_date = str(timestamp)[:10]
        
        if start_date and msg_date < start_date:
            return False
        if end_date and msg_date > end_date:
            return False
        
        return True
    
    def save_lead_analysis(
        self,
        phone: str,
        insights: Dict,
        score: Dict,
        message_count: int,
        first_message_at: datetime,
        last_message_at: datetime
    ) -> bool:
        """
        Save lead analysis results to database
        
        Args:
            phone: Phone number
            insights: Extracted insights dict
            score: Lead score dict with breakdown
            message_count: Total message count
            first_message_at: Timestamp of first message
            last_message_at: Timestamp of last message
        
        Returns:
            True if successful
        """
        if not USE_DATABASE:
            return False
        
        # Prepare analysis data
        analysis = {
            'phone': phone,
            'insights': insights,
            'score_engagement': score.get('engagement', 0),
            'score_specificity': score.get('specificity', 0),
            'score_budget': score.get('budget', 0),
            'score_location': score.get('location', 0),
            'score_visit': score.get('visit', 0),
            'score_recency': score.get('recency', 0),
            'score_conversion': score.get('conversion', 0),
            'score_total': score.get('total_score', 0),
            'stage': score.get('stage', 'COLD'),
            'priority': score.get('priority', 4),
            'message_count': message_count,
            'first_message_at': first_message_at,
            'last_message_at': last_message_at
        }
        
        # Save to database
        success = self.lead_repo.upsert(analysis)
        
        # Update processing metadata
        if success:
            self.meta_repo.update_processed(phone, last_message_at, message_count)
        
        return success
    
    def get_all_analyzed_leads(self, start_date = None, end_date = None) -> List[Dict]:
        """
        Get all leads that have been analyzed from database
        Optionally filter by date range
        
        Args:
            start_date: Optional start date (string or datetime) to filter conversations
            end_date: Optional end date (string or datetime) to filter conversations
        
        Returns list of dicts with all lead data
        """
        if not USE_DATABASE:
            return []
        
        # Convert dates to strings if needed
        start_str = str(start_date)[:10] if start_date else None
        end_str = str(end_date)[:10] if end_date else None
        
        # Get all leads
        all_leads = self.lead_repo.get_all()
        
        # If date filtering requested, filter by last_message_at
        if start_str or end_str:
            filtered_leads = []
            for lead in all_leads:
                last_msg = lead.get('last_message_at', '')
                
                # Extract date portion (YYYY-MM-DD)
                if last_msg:
                    msg_date = str(last_msg)[:10]  # Get YYYY-MM-DD portion
                    
                    # Check if within range
                    if start_str and msg_date < start_str:
                        continue
                    if end_str and msg_date > end_str:
                        continue
                    
                    filtered_leads.append(lead)
            
            return filtered_leads
        
        return all_leads
    
    def should_reprocess_phone(self, phone: str) -> bool:
        """
        Check if a phone number should be reprocessed
        Returns True if there are new messages since last processing
        """
        if not USE_DATABASE:
            return True
        
        last_processed = self.meta_repo.get_last_processed(phone)
        
        if not last_processed:
            return True
        
        # Check if there are conversations newer than last processed
        conversations = self.conv_repo.get_by_phone(phone, start_date=last_processed)
        return len(conversations) > 0
    
    def get_stats(self) -> Dict[str, int]:
        """Get database statistics"""
        if not USE_DATABASE:
            return {}
        
        from database.db_manager import get_db
        db = get_db()
        return db.get_table_stats()
    
    def check_database_available(self) -> bool:
        """Check if database is available and connected"""
        if not USE_DATABASE:
            return False
        
        try:
            from database.db_manager import get_db
            db = get_db()
            return db.test_connection()
        except:
            return False


# Global instance
_data_sync_service = None

def get_data_sync() -> DataSyncService:
    """Get global data sync service instance"""
    global _data_sync_service
    if _data_sync_service is None:
        _data_sync_service = DataSyncService()
    return _data_sync_service

