"""
Insight Extractor - Extract budget, location, family size, preferences from conversations
"""

import re
from typing import Optional, List, Tuple

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import KNOWN_LOCATIONS, INSIGHT_KEYWORDS
from src.conversation import Conversation, ConversationInsights


class InsightExtractor:
    """Extract structured insights from conversation text"""
    
    def __init__(self):
        self.locations = KNOWN_LOCATIONS
        self.keywords = INSIGHT_KEYWORDS
    
    def extract(self, conversation: Conversation) -> ConversationInsights:
        """Extract all insights from a conversation"""
        text = conversation.user_messages_text.lower()
        full_text = conversation.full_text.lower()
        
        insights = ConversationInsights()
        
        # Extract each insight type
        insights.budget, insights.budget_amount = self._extract_budget(text)
        insights.location = self._extract_location(text)
        insights.bedrooms = self._extract_bedrooms(text)
        insights.family_size = self._extract_family_size(text)
        insights.preferences = self._extract_preferences(text)
        insights.asked_for_visit = self._check_visit_request(text)
        insights.asked_for_call = self._check_call_request(text)
        insights.specificity = self._calculate_specificity(insights, conversation)
        
        return insights
    
    def _extract_budget(self, text: str) -> Tuple[Optional[str], Optional[float]]:
        """Extract budget mentions and parse amount"""
        budget_str = None
        budget_amount = None
        
        # Pattern: number + million/مليون + optional EGP/جنيه
        patterns = [
            r'(\d+(?:\.\d+)?)\s*(?:million|مليون)',
            r'(\d+(?:,\d+)*(?:\.\d+)?)\s*(?:egp|جنيه|pound)',
            r'budget\s*(?:is|of|:)?\s*(\d+(?:\.\d+)?)\s*(?:million|m)?',
            r'(\d+(?:\.\d+)?)\s*m\s*(?:egp)?',
            r'price\s*(?:range|:)?\s*(\d+(?:\.\d+)?)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    num = match.group(1).replace(',', '')
                    amount = float(num)
                    
                    # Determine if it's in millions
                    if 'million' in text or 'مليون' in text or amount < 100:
                        budget_amount = amount * 1_000_000
                        budget_str = f"{amount}M EGP"
                    else:
                        budget_amount = amount
                        budget_str = f"{int(amount):,} EGP"
                    
                    break
                except ValueError:
                    continue
        
        # Also check for keyword mentions without specific amount
        if not budget_str:
            for keyword in self.keywords['budget']:
                if keyword.lower() in text:
                    budget_str = "Budget discussed"
                    break
        
        return budget_str, budget_amount
    
    def _extract_location(self, text: str) -> Optional[str]:
        """Extract location/area preferences"""
        found_locations = []
        
        for location in self.locations:
            if location in text:
                # Capitalize properly
                found_locations.append(location.title())
        
        if found_locations:
            # Return unique locations
            return ", ".join(list(dict.fromkeys(found_locations)))
        
        return None
    
    def _extract_bedrooms(self, text: str) -> Optional[str]:
        """Extract bedroom/unit type preferences"""
        # Direct bedroom patterns
        patterns = [
            r'(\d)\s*(?:br|bed|bedroom|غرف)',
            r'(\d)\s*bed(?:room)?s?',
            r'studio',
            r'duplex|دوبلكس',
            r'penthouse|بنتهاوس',
            r'twin\s*house',
            r'townhouse',
            r'villa|فيلا',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                if pattern == r'studio':
                    return "Studio"
                elif 'duplex' in pattern:
                    return "Duplex"
                elif 'penthouse' in pattern:
                    return "Penthouse"
                elif 'twin' in pattern:
                    return "Twin House"
                elif 'townhouse' in pattern:
                    return "Townhouse"
                elif 'villa' in pattern:
                    return "Villa"
                else:
                    try:
                        num = match.group(1)
                        return f"{num} Bedroom"
                    except:
                        pass
        
        return None
    
    def _extract_family_size(self, text: str) -> Optional[str]:
        """Extract family size mentions"""
        patterns = [
            r'family\s*(?:of)?\s*(\d+)',
            r'(\d+)\s*(?:people|persons|members)',
            r'(?:me|us)\s*and\s*(?:my\s*)?(\d+)',
            r'couple',
            r'single',
            r'married',
            r'kids?|children',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                if pattern == r'couple':
                    return "Couple (2)"
                elif pattern == r'single':
                    return "Single (1)"
                elif pattern == r'married':
                    return "Married"
                elif 'kids' in pattern or 'children' in pattern:
                    return "Family with children"
                else:
                    try:
                        num = match.group(1)
                        return f"Family of {num}"
                    except:
                        pass
        
        return None
    
    def _extract_preferences(self, text: str) -> List[str]:
        """Extract property preferences"""
        found_prefs = []
        
        pref_mapping = {
            'garden': 'Garden',
            'جنينة': 'Garden',
            'view': 'Good View',
            'فيو': 'Good View',
            'sea view': 'Sea View',
            'pool view': 'Pool View',
            'ground floor': 'Ground Floor',
            'high floor': 'High Floor',
            'finishing': 'Finished',
            'تشطيب': 'Finished',
            'semi-finished': 'Semi-Finished',
            'core': 'Core & Shell',
            'compound': 'Compound',
            'pool': 'Swimming Pool',
            'parking': 'Parking',
            'جراج': 'Parking',
            'balcony': 'Balcony',
            'بلكونة': 'Balcony',
            'terrace': 'Terrace',
            'روف': 'Roof',
            'corner': 'Corner Unit',
            'prime': 'Prime Location',
            'quiet': 'Quiet Area',
            'near metro': 'Near Metro',
            'near school': 'Near Schools',
            'investment': 'Investment Purpose',
            'rental': 'Rental Income',
            'ready': 'Ready to Move',
            'installment': 'Installment Plan',
        }
        
        for keyword, pref_name in pref_mapping.items():
            if keyword in text:
                if pref_name not in found_prefs:
                    found_prefs.append(pref_name)
        
        return found_prefs
    
    def _check_visit_request(self, text: str) -> bool:
        """Check if user requested a visit"""
        for keyword in self.keywords['visit']:
            if keyword.lower() in text:
                return True
        return False
    
    def _check_call_request(self, text: str) -> bool:
        """Check if user requested a call"""
        for keyword in self.keywords['call']:
            if keyword.lower() in text:
                return True
        return False
    
    def _calculate_specificity(self, insights: ConversationInsights, conversation: Conversation) -> str:
        """
        Calculate how specific the lead's requirements are
        High: Has budget + location + bedrooms
        Medium: Has 2 of the above
        Low: Has 1 or none
        """
        specificity_score = 0
        
        if insights.budget:
            specificity_score += 1
        if insights.location:
            specificity_score += 1
        if insights.bedrooms:
            specificity_score += 1
        if insights.preferences:
            specificity_score += 0.5
        if insights.asked_for_visit or insights.asked_for_call:
            specificity_score += 1
        if conversation.message_count >= 5:
            specificity_score += 0.5
        
        if specificity_score >= 3:
            return "High"
        elif specificity_score >= 1.5:
            return "Medium"
        else:
            return "Low"
    
    def extract_all(self, conversations: dict) -> dict:
        """Extract insights for all conversations"""
        for phone, conv in conversations.items():
            conv.insights = self.extract(conv)
        return conversations


if __name__ == "__main__":
    # Test with sample text
    extractor = InsightExtractor()
    
    # Create a mock conversation
    from src.conversation import Conversation, ConversationMessage
    
    conv = Conversation(phone="+201234567890")
    conv.messages = [
        ConversationMessage(
            timestamp=None,
            user_message="I'm looking for a 3 bedroom apartment in 6th of October with a budget of 5 million EGP",
            adam_reply="Great!"
        ),
        ConversationMessage(
            timestamp=None,
            user_message="I prefer ground floor with garden. Can I visit?",
            adam_reply="Sure!"
        ),
    ]
    
    insights = extractor.extract(conv)
    print("Extracted Insights:")
    for key, value in insights.to_dict().items():
        print(f"  {key}: {value}")


