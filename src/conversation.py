"""
Conversation Data Models
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from dateutil import parser as date_parser


@dataclass
class ConversationMessage:
    """Single message in a conversation"""
    timestamp: Optional[datetime]
    user_message: str
    adam_reply: str
    client_app: Optional[str] = None
    
    @classmethod
    def from_dict(cls, data: dict) -> 'ConversationMessage':
        """Create from PostHog data dict"""
        timestamp = None
        if data.get('timestamp'):
            try:
                timestamp = date_parser.parse(data['timestamp'])
            except:
                pass
        
        return cls(
            timestamp=timestamp,
            user_message=data.get('user_message') or '',
            adam_reply=cls._clean_reply(data.get('adam_reply') or ''),
            client_app=data.get('client_app')
        )
    
    @staticmethod
    def _clean_reply(reply: str) -> str:
        """Remove metadata tags from Adam's reply"""
        if '<metadata>' in reply:
            reply = reply.split('<metadata>')[0]
        return reply.strip()


@dataclass
class ConversationInsights:
    """Extracted insights from conversation"""
    budget: Optional[str] = None
    budget_amount: Optional[float] = None
    location: Optional[str] = None
    bedrooms: Optional[str] = None
    family_size: Optional[str] = None
    preferences: List[str] = field(default_factory=list)
    specificity: str = "Low"  # Low, Medium, High
    asked_for_visit: bool = False
    asked_for_call: bool = False
    
    def to_dict(self) -> dict:
        return {
            "budget": self.budget,
            "budget_amount": self.budget_amount,
            "location": self.location,
            "bedrooms": self.bedrooms,
            "family_size": self.family_size,
            "preferences": ", ".join(self.preferences) if self.preferences else None,
            "specificity": self.specificity,
            "asked_for_visit": self.asked_for_visit,
            "asked_for_call": self.asked_for_call,
        }


@dataclass
class LeadScore:
    """Lead scoring result"""
    total_score: float = 0
    stage: str = "COLD"
    stage_color: str = "#757575"
    stage_action: str = "Low priority"
    breakdown: Dict[str, float] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        return {
            "total_score": round(self.total_score, 1),
            "stage": self.stage,
            "stage_color": self.stage_color,
            "stage_action": self.stage_action,
            "breakdown": self.breakdown,
        }


@dataclass 
class Conversation:
    """Complete conversation with a lead"""
    phone: str
    messages: List[ConversationMessage] = field(default_factory=list)
    insights: Optional[ConversationInsights] = None
    score: Optional[LeadScore] = None
    conversion_events: List[Dict[str, Any]] = field(default_factory=list)
    quality_scores: Dict[str, float] = field(default_factory=dict)
    
    @property
    def message_count(self) -> int:
        """Total conversation exchanges (user + Adam message pairs)"""
        return len(self.messages)
    
    @property
    def user_message_count(self) -> int:
        """Count of actual user messages"""
        return sum(1 for m in self.messages if m.user_message and m.user_message.strip())
    
    @property
    def adam_message_count(self) -> int:
        """Count of Adam's replies"""
        return sum(1 for m in self.messages if m.adam_reply and m.adam_reply.strip())
    
    @property
    def actual_exchanges(self) -> int:
        """Count of complete exchanges (both user and Adam messages)"""
        return sum(1 for m in self.messages if m.user_message and m.user_message.strip() and m.adam_reply and m.adam_reply.strip())
    
    @property
    def first_contact(self) -> Optional[datetime]:
        if self.messages:
            timestamps = [m.timestamp for m in self.messages if m.timestamp]
            return min(timestamps) if timestamps else None
        return None
    
    @property
    def last_contact(self) -> Optional[datetime]:
        if self.messages:
            timestamps = [m.timestamp for m in self.messages if m.timestamp]
            return max(timestamps) if timestamps else None
        return None
    
    @property
    def session_duration_minutes(self) -> float:
        if self.first_contact and self.last_contact:
            duration = (self.last_contact - self.first_contact).total_seconds() / 60
            return round(duration, 1)
        return 0
    
    @property
    def full_text(self) -> str:
        """Get all text from conversation for analysis"""
        parts = []
        for msg in self.messages:
            if msg.user_message:
                parts.append(msg.user_message)
            if msg.adam_reply:
                parts.append(msg.adam_reply)
        return " ".join(parts)
    
    @property
    def user_messages_text(self) -> str:
        """Get only user messages for insight extraction"""
        return " ".join([m.user_message for m in self.messages if m.user_message])
    
    def get_unique_sources(self) -> List[str]:
        """Get all unique client_app sources from messages"""
        sources = set()
        for msg in self.messages:
            if msg.client_app:
                sources.add(msg.client_app)
        return sorted(list(sources))
    
    def get_formatted_thread(self) -> List[Dict[str, str]]:
        """Get conversation as formatted thread"""
        thread = []
        for msg in sorted(self.messages, key=lambda x: x.timestamp or datetime.min):
            thread.append({
                "timestamp": msg.timestamp.strftime("%Y-%m-%d %H:%M") if msg.timestamp else "N/A",
                "user": msg.user_message,
                "adam": msg.adam_reply,
                "client_app": msg.client_app,
            })
        return thread
    
    def to_dict(self) -> dict:
        """Convert to dictionary for export"""
        return {
            "phone": self.phone,
            "message_count": self.message_count,
            "user_messages": self.user_message_count,
            "adam_messages": self.adam_message_count,
            "exchanges": self.actual_exchanges,
            "first_contact": self.first_contact.isoformat() if self.first_contact else None,
            "last_contact": self.last_contact.isoformat() if self.last_contact else None,
            "session_duration_minutes": self.session_duration_minutes,
            "insights": self.insights.to_dict() if self.insights else {},
            "score": self.score.to_dict() if self.score else {},
            "conversion_events": [e.get('event') for e in self.conversion_events],
            "quality_scores": self.quality_scores,
        }


class ConversationBuilder:
    """Build conversations from raw PostHog data or database data"""
    
    @staticmethod
    def build_from_db_data(db_data: Dict[str, Any]) -> Conversation:
        """
        Build a single Conversation object from database data
        
        Args:
            db_data: Dict with keys: phone, conversations, evaluations, conversion_events
        
        Returns:
            Conversation object
        """
        phone = db_data['phone']
        conv = Conversation(phone=phone)
        
        # Build messages from conversations
        for raw in db_data.get('conversations', []):
            msg = ConversationMessage.from_dict(raw)
            conv.messages.append(msg)
        
        # Process quality scores
        for raw in db_data.get('evaluations', []):
            for key in ['helpfulness', 'relevance', 'accuracy']:
                value = raw.get(key)
                if value:
                    try:
                        score = float(value)
                        if score > 0:
                            if key not in conv.quality_scores:
                                conv.quality_scores[key] = []
                            conv.quality_scores[key].append(score)
                    except (ValueError, TypeError):
                        pass
        
        # Calculate average quality scores
        avg_scores = {}
        for key, scores in conv.quality_scores.items():
            if isinstance(scores, list) and scores:
                avg_scores[key] = round(sum(scores) / len(scores), 1)
        conv.quality_scores = avg_scores
        
        # Process conversion events
        for raw in db_data.get('conversion_events', []):
            conv.conversion_events.append({
                'event': raw.get('event_type') or raw.get('event'),
                'timestamp': raw.get('timestamp')
            })
        
        return conv
    
    @staticmethod
    def build_from_raw_data(
        raw_conversations: List[dict],
        raw_evaluations: List[dict],
        raw_conversions: List[dict]
    ) -> Dict[str, Conversation]:
        """
        Build Conversation objects from raw PostHog data
        Returns dict keyed by phone number
        """
        conversations: Dict[str, Conversation] = {}
        
        # Process conversations (message_history events)
        for raw in raw_conversations:
            phone = raw.get('phone', '')
            if not phone:
                continue
            
            if phone not in conversations:
                conversations[phone] = Conversation(phone=phone)
            
            msg = ConversationMessage.from_dict(raw)
            conversations[phone].messages.append(msg)
        
        # Process quality scores
        for raw in raw_evaluations:
            phone = raw.get('phone', '')
            if phone and phone in conversations:
                conv = conversations[phone]
                
                # Average the scores
                for key in ['helpfulness', 'relevance', 'accuracy']:
                    value = raw.get(key)
                    if value:
                        try:
                            score = float(value)
                            if score > 0:
                                if key not in conv.quality_scores:
                                    conv.quality_scores[key] = []
                                conv.quality_scores[key].append(score)
                        except (ValueError, TypeError):
                            pass
        
        # Calculate average quality scores
        for conv in conversations.values():
            avg_scores = {}
            for key, scores in conv.quality_scores.items():
                if isinstance(scores, list) and scores:
                    avg_scores[key] = round(sum(scores) / len(scores), 1)
            conv.quality_scores = avg_scores
        
        # Process conversion events
        for raw in raw_conversions:
            phone = raw.get('phone', '')
            if phone and phone in conversations:
                conversations[phone].conversion_events.append({
                    'event': raw.get('event'),
                    'timestamp': raw.get('timestamp')
                })
        
        return conversations


