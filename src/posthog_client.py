"""
Optimized PostHog API Client with caching and date-range queries
"""

import os
import json
import hashlib
import requests
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import (
    POSTHOG_HOST, POSTHOG_PROJECT_ID, POSTHOG_API_KEY,
    EVENTS, CACHE_DIR, CACHE_EXPIRY_HOURS
)


class PostHogClient:
    """Optimized PostHog API client with caching"""
    
    def __init__(self):
        self.host = POSTHOG_HOST
        self.project_id = POSTHOG_PROJECT_ID
        self.api_key = POSTHOG_API_KEY
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        self.cache_dir = CACHE_DIR
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def _get_cache_key(self, query: str) -> str:
        """Generate cache key from query"""
        return hashlib.md5(query.encode()).hexdigest()
    
    def _get_cache_path(self, cache_key: str) -> str:
        """Get cache file path"""
        return os.path.join(self.cache_dir, f"{cache_key}.json")
    
    def _is_cache_valid(self, cache_path: str) -> bool:
        """Check if cache file exists and is not expired"""
        if not os.path.exists(cache_path):
            return False
        
        file_time = datetime.fromtimestamp(os.path.getmtime(cache_path))
        expiry_time = datetime.now() - timedelta(hours=CACHE_EXPIRY_HOURS)
        return file_time > expiry_time
    
    def _read_cache(self, cache_path: str) -> Optional[dict]:
        """Read data from cache"""
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return None
    
    def _write_cache(self, cache_path: str, data: dict):
        """Write data to cache"""
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, default=str)
        except:
            pass  # Silently fail cache writes
    
    def _query(self, hogql: str, use_cache: bool = True) -> dict:
        """Execute a HogQL query with optional caching"""
        cache_key = self._get_cache_key(hogql)
        cache_path = self._get_cache_path(cache_key)
        
        # Check cache first
        if use_cache and self._is_cache_valid(cache_path):
            cached = self._read_cache(cache_path)
            if cached:
                return cached
        
        # Make API request
        url = f"{self.host}/api/projects/{self.project_id}/query/"
        payload = {
            "query": {
                "kind": "HogQLQuery",
                "query": hogql
            }
        }
        
        response = requests.post(url, headers=self.headers, json=payload)
        response.raise_for_status()
        result = response.json()
        
        # Cache the result
        if use_cache:
            self._write_cache(cache_path, result)
        
        return result
    
    def get_conversations(
        self, 
        start_date: datetime, 
        end_date: datetime,
        limit: int = 50000
    ) -> List[Dict[str, Any]]:
        """
        Fetch conversations within date range
        Optimized: Single query for all users
        """
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d 23:59:59')
        
        query = f"""
        SELECT 
            distinct_id as phone,
            properties.user_message as user_message,
            properties.reply as adam_reply,
            properties.wa_message_received as wa_message_received,
            properties.client_app as client_app,
            timestamp
        FROM events 
        WHERE event = '{EVENTS["MESSAGE_HISTORY"]}'
            AND timestamp >= toDateTime('{start_str}')
            AND timestamp <= toDateTime('{end_str}')
        ORDER BY distinct_id, timestamp ASC
        LIMIT {limit}
        """
        
        result = self._query(query, use_cache=False)  # Don't cache date-range queries
        columns = result.get("columns", [])
        rows = result.get("results", [])
        
        return [dict(zip(columns, row)) for row in rows]
    
    def get_evaluations(
        self,
        start_date: datetime,
        end_date: datetime,
        limit: int = 50000
    ) -> List[Dict[str, Any]]:
        """Fetch quality evaluations within date range"""
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d 23:59:59')
        
        query = f"""
        SELECT 
            distinct_id as phone,
            properties.Helpfulness_score as helpfulness,
            properties.Relevance_score as relevance,
            properties.Accuracy_score as accuracy,
            timestamp
        FROM events 
        WHERE event = '{EVENTS["EVALUATIONS"]}'
            AND timestamp >= toDateTime('{start_str}')
            AND timestamp <= toDateTime('{end_str}')
        ORDER BY timestamp ASC
        LIMIT {limit}
        """
        
        result = self._query(query, use_cache=False)
        columns = result.get("columns", [])
        rows = result.get("results", [])
        
        return [dict(zip(columns, row)) for row in rows]
    
    def get_message_sources(
        self,
        start_date: datetime,
        end_date: datetime,
        limit: int = 50000
    ) -> List[Dict[str, Any]]:
        """
        Fetch wa_message_received events to get client_app (message source)
        """
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d 23:59:59')
        
        query = f"""
        SELECT 
            distinct_id as phone,
            properties.client_app as client_app,
            timestamp
        FROM events 
        WHERE event = 'wa_message_received'
            AND timestamp >= toDateTime('{start_str}')
            AND timestamp <= toDateTime('{end_str}')
        ORDER BY distinct_id, timestamp ASC
        LIMIT {limit}
        """
        
        result = self._query(query, use_cache=False)
        columns = result.get("columns", [])
        rows = result.get("results", [])
        
        return [dict(zip(columns, row)) for row in rows]
    
    def get_conversion_events(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """Fetch conversion events (brochure, appointment, site visit)"""
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d 23:59:59')
        
        conversion_events = [
            EVENTS["APPOINTMENT_BOOKED"],
            EVENTS["SEND_BROCHURE"],
            EVENTS["SITE_VISIT"],
            EVENTS["HUMAN_HANDOVER"],
        ]
        events_str = "', '".join(conversion_events)
        
        query = f"""
        SELECT 
            distinct_id as phone,
            event,
            timestamp
        FROM events 
        WHERE event IN ('{events_str}')
            AND timestamp >= toDateTime('{start_str}')
            AND timestamp <= toDateTime('{end_str}')
        ORDER BY timestamp ASC
        """
        
        result = self._query(query, use_cache=False)
        columns = result.get("columns", [])
        rows = result.get("results", [])
        
        return [dict(zip(columns, row)) for row in rows]
    
    def get_summary_stats(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> dict:
        """Get summary statistics for date range"""
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d 23:59:59')
        
        query = f"""
        SELECT 
            count(DISTINCT distinct_id) as unique_users,
            count(*) as total_messages
        FROM events 
        WHERE event = '{EVENTS["MESSAGE_HISTORY"]}'
            AND timestamp >= toDateTime('{start_str}')
            AND timestamp <= toDateTime('{end_str}')
        """
        
        result = self._query(query, use_cache=False)
        rows = result.get("results", [])
        
        if rows:
            return {
                "unique_users": rows[0][0],
                "total_messages": rows[0][1],
                "start_date": start_str,
                "end_date": end_str
            }
        return {}
    
    def clear_cache(self):
        """Clear all cached data"""
        if os.path.exists(self.cache_dir):
            for f in os.listdir(self.cache_dir):
                if f.endswith('.json'):
                    os.remove(os.path.join(self.cache_dir, f))


if __name__ == "__main__":
    # Test the client
    from config.settings import get_default_date_range
    
    client = PostHogClient()
    start, end = get_default_date_range()
    
    print(f"Testing PostHog connection for {start.date()} to {end.date()}...")
    stats = client.get_summary_stats(start, end)
    print(f"[OK] Found {stats.get('unique_users', 0)} users, {stats.get('total_messages', 0)} messages")


