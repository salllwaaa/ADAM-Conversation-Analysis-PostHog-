"""
Enhanced Lead Scorer with detailed scoring components
"""

from datetime import datetime, timedelta
from typing import Optional, Dict

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import SCORING_WEIGHTS, LEAD_STAGES
from src.conversation import Conversation, LeadScore


class LeadScorer:
    """
    Lead Scoring Algorithm
    
    Score Components (Total: 100 points):
    - Engagement (20 pts): Message count
    - Specificity (20 pts): Detail level of questions
    - Budget Mentioned (15 pts): Explicit budget
    - Location Interest (10 pts): Specific area
    - Visit/Call Request (15 pts): Action requests
    - Recency (10 pts): Recent conversations
    - Conversion Events (10 pts): Brochure, appointment
    """
    
    def __init__(self):
        self.weights = SCORING_WEIGHTS
        self.stages = LEAD_STAGES
    
    def score(self, conversation: Conversation) -> LeadScore:
        """Calculate lead score for a conversation"""
        breakdown = {}
        
        # 1. Engagement Score (max 20 pts)
        breakdown['engagement'] = self._score_engagement(conversation)
        
        # 2. Specificity Score (max 20 pts)
        breakdown['specificity'] = self._score_specificity(conversation)
        
        # 3. Budget Mentioned (max 15 pts)
        breakdown['budget'] = self._score_budget(conversation)
        
        # 4. Location Interest (max 10 pts)
        breakdown['location'] = self._score_location(conversation)
        
        # 5. Visit/Call Request (max 15 pts)
        breakdown['visit_call'] = self._score_visit_call(conversation)
        
        # 6. Recency (max 10 pts)
        breakdown['recency'] = self._score_recency(conversation)
        
        # 7. Conversion Events (max 10 pts)
        breakdown['conversions'] = self._score_conversions(conversation)
        
        # Calculate total
        total = sum(breakdown.values())
        total = min(100, max(0, total))  # Clamp to 0-100
        
        # Determine stage
        stage_name, stage_info = self._determine_stage(total)
        
        return LeadScore(
            total_score=round(total, 1),
            stage=stage_name,
            stage_color=stage_info['color'],
            stage_action=stage_info['action'],
            breakdown={k: round(v, 1) for k, v in breakdown.items()}
        )
    
    def _score_engagement(self, conv: Conversation) -> float:
        """
        Score based on message count
        1-3 messages: 5 pts
        4-8 messages: 12 pts
        9+ messages: 20 pts
        """
        max_pts = self.weights.get('engagement', 20)
        count = conv.message_count
        
        if count <= 0:
            return 0
        elif count <= 3:
            return max_pts * 0.25  # 5 pts
        elif count <= 8:
            return max_pts * 0.6   # 12 pts
        else:
            return max_pts         # 20 pts
    
    def _score_specificity(self, conv: Conversation) -> float:
        """
        Score based on how detailed the lead's questions are
        Uses insights.specificity: High/Medium/Low
        """
        max_pts = self.weights.get('specificity', 20)
        
        if not conv.insights:
            return 0
        
        specificity = conv.insights.specificity
        
        if specificity == "High":
            return max_pts
        elif specificity == "Medium":
            return max_pts * 0.5
        else:
            return max_pts * 0.15
    
    def _score_budget(self, conv: Conversation) -> float:
        """
        Score based on budget mention
        Explicit budget = full points
        Budget discussed = half points
        """
        max_pts = self.weights.get('budget_mentioned', 15)
        
        if not conv.insights:
            return 0
        
        if conv.insights.budget_amount:
            return max_pts  # Specific amount mentioned
        elif conv.insights.budget:
            return max_pts * 0.5  # Budget discussed
        
        return 0
    
    def _score_location(self, conv: Conversation) -> float:
        """
        Score based on location/area interest
        Specific area = full points
        """
        max_pts = self.weights.get('location_interest', 10)
        
        if not conv.insights:
            return 0
        
        if conv.insights.location:
            return max_pts
        
        return 0
    
    def _score_visit_call(self, conv: Conversation) -> float:
        """
        Score based on visit/call requests
        Visit request = 15 pts
        Call request = 10 pts
        Both = 15 pts (max)
        """
        max_pts = self.weights.get('visit_call_request', 15)
        
        if not conv.insights:
            return 0
        
        if conv.insights.asked_for_visit:
            return max_pts
        elif conv.insights.asked_for_call:
            return max_pts * 0.67  # ~10 pts
        
        return 0
    
    def _score_recency(self, conv: Conversation) -> float:
        """
        Score based on how recent the last contact was
        Today = 10 pts
        1-2 days = 8 pts
        3-4 days = 5 pts
        5-7 days = 2 pts
        7+ days = 0 pts
        """
        max_pts = self.weights.get('recency', 10)
        
        last_contact = conv.last_contact
        if not last_contact:
            return 0
        
        # Make timezone-aware comparison
        now = datetime.now(last_contact.tzinfo) if last_contact.tzinfo else datetime.now()
        days_ago = (now - last_contact).days
        
        if days_ago <= 0:
            return max_pts
        elif days_ago <= 2:
            return max_pts * 0.8
        elif days_ago <= 4:
            return max_pts * 0.5
        elif days_ago <= 7:
            return max_pts * 0.2
        else:
            return 0
    
    def _score_conversions(self, conv: Conversation) -> float:
        """
        Score based on conversion events
        Appointment = 10 pts
        Site visit = 8 pts
        Brochure = 5 pts
        Human handover = 3 pts
        """
        max_pts = self.weights.get('conversion_events', 10)
        
        if not conv.conversion_events:
            return 0
        
        score = 0
        for event in conv.conversion_events:
            event_type = event.get('event', '').lower()
            
            if 'appointment' in event_type:
                score += max_pts
            elif 'site_visit' in event_type:
                score += max_pts * 0.8
            elif 'brochure' in event_type:
                score += max_pts * 0.5
            elif 'handover' in event_type or 'hand_off' in event_type:
                score += max_pts * 0.3
        
        return min(score, max_pts)  # Cap at max
    
    def _determine_stage(self, score: float) -> tuple:
        """Determine lead stage based on score"""
        for stage_name, stage_info in sorted(
            self.stages.items(), 
            key=lambda x: -x[1]['min_score']
        ):
            if score >= stage_info['min_score']:
                return stage_name, stage_info
        
        return "COLD", self.stages["COLD"]
    
    def score_all(self, conversations: Dict[str, Conversation]) -> Dict[str, Conversation]:
        """Score all conversations"""
        for phone, conv in conversations.items():
            conv.score = self.score(conv)
        return conversations
    
    def get_scoring_explanation(self) -> str:
        """Get human-readable explanation of scoring criteria"""
        return """
Lead Scoring Criteria (Total: 100 points)
==========================================

1. ENGAGEMENT (20 pts max)
   - 1-3 messages: 5 pts
   - 4-8 messages: 12 pts  
   - 9+ messages: 20 pts

2. SPECIFICITY (20 pts max)
   - High detail (budget + location + bedrooms): 20 pts
   - Medium detail: 10 pts
   - Low detail: 3 pts

3. BUDGET MENTIONED (15 pts max)
   - Specific amount mentioned: 15 pts
   - Budget discussed: 7.5 pts

4. LOCATION INTEREST (10 pts max)
   - Specific area mentioned: 10 pts

5. VISIT/CALL REQUEST (15 pts max)
   - Asked for visit: 15 pts
   - Asked for call: 10 pts

6. RECENCY (10 pts max)
   - Today: 10 pts
   - 1-2 days ago: 8 pts
   - 3-4 days ago: 5 pts
   - 5-7 days ago: 2 pts

7. CONVERSION EVENTS (10 pts max)
   - Appointment booked: 10 pts
   - Site visit: 8 pts
   - Brochure sent: 5 pts

Lead Stages:
- HOT (70-100): Immediate follow-up
- WARM (45-69): Follow up within 24-48 hrs
- NURTURE (25-44): Add to drip campaign
- COLD (0-24): Low priority
"""


if __name__ == "__main__":
    scorer = LeadScorer()
    print(scorer.get_scoring_explanation())


