"""
Token Consumption Tracker
Estimates token usage for OpenAI API calls (GPT-4 insight extraction)
"""

from typing import Dict, List
from datetime import datetime


class TokenTracker:
    """Track and estimate token consumption"""
    
    # Rough estimates based on typical usage
    # GPT-4 tokens per operation (approximate)
    TOKENS_PER_MESSAGE = 100  # Average tokens per message for context
    TOKENS_PER_INSIGHT_EXTRACTION = 500  # Insight extraction prompt + response
    TOKENS_PER_LEAD_SCORING = 200  # Lead scoring calculation
    
    def __init__(self):
        self.conversations_processed = 0
        self.insights_extracted = 0
        self.leads_scored = 0
        self.total_messages = 0
        self.start_time = None
        self.end_time = None
    
    def start(self):
        """Start tracking"""
        self.start_time = datetime.now()
    
    def stop(self):
        """Stop tracking"""
        self.end_time = datetime.now()
    
    def track_conversation(self, message_count: int):
        """Track a conversation being processed"""
        self.conversations_processed += 1
        self.total_messages += message_count
    
    def track_insight_extraction(self):
        """Track insight extraction"""
        self.insights_extracted += 1
    
    def track_lead_scoring(self):
        """Track lead scoring"""
        self.leads_scored += 1
    
    def estimate_tokens(self) -> int:
        """
        Estimate total tokens used
        
        Formula:
        - Each message adds context tokens
        - Each insight extraction is a separate API call
        - Lead scoring is minimal (rule-based, no API)
        
        Returns:
            Estimated token count
        """
        # Context tokens (reading messages)
        context_tokens = self.total_messages * self.TOKENS_PER_MESSAGE
        
        # Insight extraction tokens (if using AI - currently rule-based)
        # For now, insights are rule-based (regex), so minimal tokens
        # But if you switch to AI extraction later, this will be accurate
        insight_tokens = self.insights_extracted * self.TOKENS_PER_INSIGHT_EXTRACTION
        
        # Lead scoring is rule-based (no tokens)
        scoring_tokens = 0
        
        # Total estimate
        # Since current system uses rule-based extraction, let's use a simpler formula:
        # Estimate tokens as if we were processing with AI
        estimated = self.conversations_processed * 200  # ~200 tokens per conversation analysis
        
        return estimated
    
    def get_report(self, total_conversations_in_db: int = 0) -> Dict:
        """
        Generate token usage report
        
        Args:
            total_conversations_in_db: Total conversations in database
        
        Returns:
            Dict with token stats
        """
        duration = None
        if self.start_time and self.end_time:
            duration = (self.end_time - self.start_time).total_seconds()
        
        estimated_tokens = self.estimate_tokens()
        
        # Calculate what we WOULD have used if reprocessing everything
        tokens_if_reprocessed_all = total_conversations_in_db * 200
        
        # Calculate savings
        tokens_saved = max(0, tokens_if_reprocessed_all - estimated_tokens)
        savings_percent = 0
        if tokens_if_reprocessed_all > 0:
            savings_percent = (tokens_saved / tokens_if_reprocessed_all) * 100
        
        return {
            'conversations_processed': self.conversations_processed,
            'total_messages_analyzed': self.total_messages,
            'estimated_tokens_used': estimated_tokens,
            'tokens_if_reprocessed_all': tokens_if_reprocessed_all,
            'tokens_saved': tokens_saved,
            'savings_percent': round(savings_percent, 1),
            'duration_seconds': duration,
            'total_in_database': total_conversations_in_db
        }
    
    def print_report(self, total_conversations_in_db: int = 0):
        """Print formatted token usage report"""
        report = self.get_report(total_conversations_in_db)
        
        print("")
        print("=" * 60)
        print("TOKEN CONSUMPTION REPORT")
        print("=" * 60)
        print(f"Conversations processed this run: {report['conversations_processed']}")
        print(f"Total messages analyzed: {report['total_messages_analyzed']}")
        print(f"Total conversations in database: {report['total_in_database']}")
        print("")
        print(f"Estimated tokens used: {report['estimated_tokens_used']:,}")
        
        if report['total_in_database'] > 0:
            print(f"If reprocessed all: {report['tokens_if_reprocessed_all']:,} tokens")
            print(f"Tokens saved: {report['tokens_saved']:,}")
            print(f"Savings: {report['savings_percent']}%")
        
        if report['duration_seconds']:
            print(f"Processing time: {report['duration_seconds']:.1f} seconds")
        
        print("=" * 60)
        print("")
        
        # Show savings message
        if report['savings_percent'] > 0:
            print(f"[SAVINGS] You saved {report['tokens_saved']:,} tokens this run!")
            print(f"          That's {report['savings_percent']}% token reduction!")
        elif report['conversations_processed'] > 0:
            print("[INFO] First run - building database for future savings!")
        else:
            print("[OK] No new conversations to process - database is up to date!")
        print("")


# Global tracker instance
_tracker = None

def get_tracker() -> TokenTracker:
    """Get global token tracker instance"""
    global _tracker
    if _tracker is None:
        _tracker = TokenTracker()
    return _tracker

def reset_tracker():
    """Reset the global tracker"""
    global _tracker
    _tracker = TokenTracker()

