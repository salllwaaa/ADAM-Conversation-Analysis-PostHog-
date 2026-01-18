"""
Query conversation history for a specific phone number
Usage: python query_phone.py <phone_number>
Example: python query_phone.py 01060538969
"""

import sys
import os
from datetime import datetime

# Configure encoding for Windows console
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import ConversationRepository, LeadAnalysisRepository
import json


def format_timestamp(ts):
    """Format timestamp for display"""
    if isinstance(ts, str):
        try:
            dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
            return dt.strftime('%Y-%m-%d %H:%M')
        except:
            return ts
    return str(ts)


def query_phone_history(phone_number):
    """Query and display complete conversation history for a phone number"""
    
    # Clean phone number (remove spaces, dashes)
    phone_clean = phone_number.replace(' ', '').replace('-', '').strip()
    
    # Try different formats
    phone_variations = [
        phone_clean,
        f"+2{phone_clean}" if phone_clean.startswith('01') else phone_clean,
        f"2{phone_clean}" if phone_clean.startswith('01') else phone_clean,
        f"+{phone_clean}",
    ]
    
    print("=" * 80)
    print(f"CONVERSATION HISTORY FOR: {phone_number}")
    print("=" * 80)
    print("")
    
    conv_repo = ConversationRepository()
    lead_repo = LeadAnalysisRepository()
    
    conversations = []
    lead_analysis = None
    
    # Try each variation
    for phone_variant in phone_variations:
        conversations = conv_repo.get_by_phone(phone_variant)
        if conversations:
            phone_clean = phone_variant
            lead_analysis = lead_repo.get_by_phone(phone_variant)
            break
    
    if not conversations:
        print(f"[ERROR] No conversations found for phone number: {phone_number}")
        print("")
        print("Tried these variations:")
        for variant in phone_variations:
            print(f"  - {variant}")
        print("")
        print("Available phone numbers in database:")
        all_phones = conv_repo.db.execute_query(
            "SELECT DISTINCT phone FROM conversations LIMIT 10"
        )
        for p in all_phones:
            print(f"  - {p['phone']}")
        return
    
    # Display lead analysis if available
    if lead_analysis:
        print("LEAD ANALYSIS")
        print("-" * 80)
        print(f"Phone: {phone_clean}")
        print(f"Score: {lead_analysis['score_total']} / 100")
        print(f"Stage: {lead_analysis['stage']}")
        print(f"Priority: {lead_analysis['priority']}")
        print(f"Total Messages: {lead_analysis['message_count']}")
        print(f"First Contact: {format_timestamp(lead_analysis['first_message_at'])}")
        print(f"Last Contact: {format_timestamp(lead_analysis['last_message_at'])}")
        
        if lead_analysis.get('insights'):
            insights = lead_analysis['insights']
            if isinstance(insights, str):
                insights = json.loads(insights)
            
            print("")
            print("EXTRACTED INSIGHTS")
            print("-" * 80)
            if insights.get('budget'):
                print(f"Budget: {insights['budget']}")
            if insights.get('location'):
                print(f"Location: {insights['location']}")
            if insights.get('bedrooms'):
                print(f"Type: {insights['bedrooms']}")
            if insights.get('preferences'):
                print(f"Preferences: {insights['preferences']}")
            if insights.get('asked_for_visit'):
                print("[OK] Requested site visit")
            if insights.get('asked_for_call'):
                print("[OK] Requested callback")
        
        print("")
    
    # Display conversation history
    print("CONVERSATION HISTORY")
    print("-" * 80)
    print(f"Total Messages: {len(conversations)}")
    print("")
    
    for i, msg in enumerate(conversations, 1):
        timestamp = format_timestamp(msg['timestamp'])
        print(f"[{i}] {timestamp}")
        print("-" * 80)
        
        if msg.get('user_message'):
            print(f"USER: {msg['user_message']}")
        
        if msg.get('adam_reply'):
            # Truncate long replies
            reply = msg['adam_reply']
            if len(reply) > 200:
                reply = reply[:200] + "..."
            print(f"ADAM: {reply}")
        
        print("")
    
    print("=" * 80)
    print(f"END OF CONVERSATION HISTORY FOR: {phone_number}")
    print("=" * 80)
    print("")
    
    # Export option
    export_path = f"conversation_history_{phone_clean}.txt"
    try:
        with open(export_path, 'w', encoding='utf-8') as f:
            f.write(f"CONVERSATION HISTORY FOR: {phone_number}\n")
            f.write(f"Phone: {phone_clean}\n")
            f.write("=" * 80 + "\n\n")
            
            if lead_analysis:
                f.write("LEAD ANALYSIS\n")
                f.write(f"Score: {lead_analysis['score_total']} / 100\n")
                f.write(f"Stage: {lead_analysis['stage']}\n")
                f.write(f"Priority: {lead_analysis['priority']}\n\n")
            
            f.write(f"CONVERSATION HISTORY ({len(conversations)} messages)\n")
            f.write("=" * 80 + "\n\n")
            
            for i, msg in enumerate(conversations, 1):
                timestamp = format_timestamp(msg['timestamp'])
                f.write(f"[{i}] {timestamp}\n")
                f.write("-" * 80 + "\n")
                
                if msg.get('user_message'):
                    f.write(f"User: {msg['user_message']}\n")
                
                if msg.get('adam_reply'):
                    f.write(f"Adam: {msg['adam_reply']}\n")
                
                f.write("\n")
        
        print(f"[OK] Conversation exported to: {export_path}")
    except Exception as e:
        print(f"[WARNING] Could not export to file: {e}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python query_phone.py <phone_number>")
        print("Example: python query_phone.py 01060538969")
        print("Example: python query_phone.py +201060538969")
        sys.exit(1)
    
    phone_number = sys.argv[1]
    query_phone_history(phone_number)

