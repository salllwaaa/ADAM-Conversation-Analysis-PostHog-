"""
Verify that we have complete message data for the specified date range
Checks PostHog API vs Database to ensure no messages are missing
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.posthog_client import PostHogClient
from database import ConversationRepository
from src.phone_normalizer import normalize_phone

def verify_data_completeness(start_date, end_date):
    """
    Verify that database has all messages from PostHog for the date range
    """
    
    # Convert to string for comparison
    start_str = str(start_date)[:10]
    end_str = str(end_date)[:10]
    
    print("=" * 80)
    print("DATA COMPLETENESS VERIFICATION")
    print("=" * 80)
    print(f"Date Range: {start_str} to {end_str}")
    print("")
    
    # Step 1: Fetch from PostHog
    print("[1/3] Fetching data from PostHog...")
    client = PostHogClient()
    
    conversations_raw = client.get_conversations(start_date, end_date)
    print(f"  PostHog returned: {len(conversations_raw)} conversation records")
    
    # Group by phone
    posthog_by_phone = {}
    
    for conv in conversations_raw:
        phone = conv.get('phone', '')
        normalized = normalize_phone(phone)
        
        if normalized not in posthog_by_phone:
            posthog_by_phone[normalized] = []
        posthog_by_phone[normalized].append(conv)
    
    print(f"  Unique phone numbers: {len(posthog_by_phone)}")
    print("")
    
    # Step 2: Check database
    print("[2/3] Checking database...")
    conv_repo = ConversationRepository()
    
    db_by_phone = {}
    for phone in posthog_by_phone.keys():
        conversations = conv_repo.get_by_phone(phone)
        
        # Filter by date range
        filtered = [
            c for c in conversations
            if start_str <= c.get('timestamp', '')[:10] <= end_str
        ]
        
        db_by_phone[phone] = filtered
    
    print(f"  Database checked for {len(db_by_phone)} phone numbers")
    print("")
    
    # Step 3: Compare
    print("[3/3] Comparing PostHog vs Database...")
    print("-" * 80)
    
    mismatches = []
    perfect_matches = 0
    
    for phone in sorted(posthog_by_phone.keys()):
        posthog_count = len(posthog_by_phone[phone])
        db_count = len(db_by_phone.get(phone, []))
        
        if posthog_count == db_count:
            perfect_matches += 1
        else:
            mismatches.append({
                'phone': phone,
                'posthog': posthog_count,
                'database': db_count,
                'missing': posthog_count - db_count
            })
    
    if not mismatches:
        print(f"[EXCELLENT] All {len(posthog_by_phone)} phone numbers have complete data!")
        print("")
        print(f"  PostHog messages: {len(conversations_raw)}")
        print(f"  Database messages: {sum(len(msgs) for msgs in db_by_phone.values())}")
        print(f"  Match: 100% [OK]")
    else:
        print(f"[WARNING] Found {len(mismatches)} phone numbers with data mismatches:")
        print("")
        
        for mismatch in mismatches[:10]:  # Show first 10
            print(f"  {mismatch['phone']}")
            print(f"    PostHog: {mismatch['posthog']} messages")
            print(f"    Database: {mismatch['database']} messages")
            print(f"    Missing: {mismatch['missing']} messages")
            print("")
        
        if len(mismatches) > 10:
            print(f"  ... and {len(mismatches) - 10} more")
            print("")
    
    print("=" * 80)
    print("DETAILED BREAKDOWN (Top 5 leads by message count)")
    print("=" * 80)
    
    # Show top 5 leads
    top_leads = sorted(posthog_by_phone.items(), key=lambda x: len(x[1]), reverse=True)[:5]
    
    for phone, messages in top_leads:
        db_messages = db_by_phone.get(phone, [])
        
        # Get date ranges
        posthog_dates = [m.get('timestamp', '')[:10] for m in messages if m.get('timestamp')]
        db_dates = [m.get('timestamp', '')[:10] for m in db_messages if m.get('timestamp')]
        
        posthog_first = min(posthog_dates) if posthog_dates else 'N/A'
        posthog_last = max(posthog_dates) if posthog_dates else 'N/A'
        db_first = min(db_dates) if db_dates else 'N/A'
        db_last = max(db_dates) if db_dates else 'N/A'
        
        match = "[OK]" if len(messages) == len(db_messages) else "[MISMATCH]"
        
        print(f"Phone: {phone}")
        print(f"  PostHog: {len(messages)} messages ({posthog_first} to {posthog_last})")
        print(f"  Database: {len(db_messages)} messages ({db_first} to {db_last})")
        print(f"  Status: {match}")
        print("")
    
    print("=" * 80)
    
    return len(mismatches) == 0


if __name__ == "__main__":
    # Use same date range as your last run
    start_date = datetime(2026, 1, 1)
    end_date = datetime(2026, 1, 18)
    
    if len(sys.argv) > 2:
        start_date = datetime.strptime(sys.argv[1], '%Y-%m-%d')
        end_date = datetime.strptime(sys.argv[2], '%Y-%m-%d')
    
    is_complete = verify_data_completeness(start_date, end_date)
    
    if is_complete:
        print("[SUCCESS] Database has complete data for the specified date range!")
        print("          You can trust that all messages are included.")
    else:
        print("[ACTION REQUIRED] Some messages may be missing.")
        print("                  Run: python main.py --start 2026-01-01 --end 2026-01-18")
        print("                  This will re-sync any missing data.")

