"""
Repository for run statistics tracking
"""

from datetime import datetime
from typing import List, Dict, Optional

from .db_manager import get_db


class RunStatisticsRepository:
    """Handles operations for run_statistics table"""
    
    def __init__(self):
        self.db = get_db()
    
    def save_run_stats(self, stats: Dict) -> bool:
        """
        Save statistics for a completed run
        
        Args:
            stats: Dict with run statistics
        
        Returns:
            True if successful
        """
        query = """
            INSERT INTO run_statistics (
                date_range_start, date_range_end,
                total_leads, new_leads_processed, existing_leads_loaded,
                total_messages_fetched, new_messages_stored,
                estimated_tokens_used,
                hot_leads, warm_leads, nurture_leads, cold_leads,
                execution_time_seconds
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        params = (
            stats.get('date_range_start'),
            stats.get('date_range_end'),
            stats.get('total_leads', 0),
            stats.get('new_leads_processed', 0),
            stats.get('existing_leads_loaded', 0),
            stats.get('total_messages_fetched', 0),
            stats.get('new_messages_stored', 0),
            stats.get('estimated_tokens_used', 0),
            stats.get('hot_leads', 0),
            stats.get('warm_leads', 0),
            stats.get('nurture_leads', 0),
            stats.get('cold_leads', 0),
            stats.get('execution_time_seconds', 0)
        )
        
        try:
            self.db.execute_query(query, params, fetch=False)
            return True
        except Exception as e:
            print(f"[DB ERROR] Failed to save run statistics: {e}")
            return False
    
    def get_last_run(self) -> Optional[Dict]:
        """Get statistics from the last run"""
        query = """
            SELECT *
            FROM run_statistics
            ORDER BY run_date DESC
            LIMIT 1
        """
        
        results = self.db.execute_query(query)
        return results[0] if results else None
    
    def get_recent_runs(self, limit: int = 10) -> List[Dict]:
        """Get statistics from recent runs"""
        query = """
            SELECT *
            FROM run_statistics
            ORDER BY run_date DESC
            LIMIT ?
        """
        
        return self.db.execute_query(query, (limit,))
    
    def get_total_tokens_saved(self) -> Dict:
        """
        Calculate total tokens saved by using incremental processing
        
        Returns:
            Dict with savings statistics
        """
        query = """
            SELECT 
                COUNT(*) as total_runs,
                SUM(estimated_tokens_used) as total_tokens_used,
                AVG(estimated_tokens_used) as avg_tokens_per_run,
                MIN(estimated_tokens_used) as min_tokens,
                MAX(estimated_tokens_used) as max_tokens
            FROM run_statistics
        """
        
        results = self.db.execute_query(query)
        
        if results and results[0]:
            stats = results[0]
            
            # Estimate what it would have cost without incremental processing
            # Assume first run is baseline, subsequent runs would have been similar
            if stats['total_runs'] > 1 and stats['max_tokens']:
                baseline_per_run = stats['max_tokens']  # Largest run (likely the first)
                estimated_without_db = baseline_per_run * stats['total_runs']
                actual_used = stats['total_tokens_used'] or 0
                tokens_saved = estimated_without_db - actual_used
                savings_percentage = (tokens_saved / estimated_without_db * 100) if estimated_without_db > 0 else 0
                
                return {
                    'total_runs': stats['total_runs'],
                    'total_tokens_used': actual_used,
                    'estimated_without_db': estimated_without_db,
                    'tokens_saved': tokens_saved,
                    'savings_percentage': round(savings_percentage, 1),
                    'avg_tokens_per_run': round(stats['avg_tokens_per_run'] or 0, 0)
                }
        
        return {
            'total_runs': 0,
            'total_tokens_used': 0,
            'estimated_without_db': 0,
            'tokens_saved': 0,
            'savings_percentage': 0,
            'avg_tokens_per_run': 0
        }

