"""
Validate message counts across all leads in the database
Shows summary statistics to verify accuracy
"""

import sys
import os
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import ConversationRepository, LeadAnalysisRepository


def validate_counts():
    """Validate and display message count statistics"""
    
    print("=" * 80)
    print("MESSAGE COUNT VALIDATION")
    print("=" * 80)
    print("")
    
    conv_repo = ConversationRepository()
    lead_repo = LeadAnalysisRepository()
    
    # Get all leads
    leads = lead_repo.get_all()
    
    print(f"Total Leads in Database: {len(leads)}")
    print("")
    
    # Statistics
    total_messages = 0
    hot_leads = []
    warm_leads = []
    
    for lead in leads:
        total_messages += lead['message_count']
        
        if lead['stage'] == 'HOT':
            hot_leads.append(lead)
        elif lead['stage'] == 'WARM':
            warm_leads.append(lead)
    
    print(f"Total Messages Across All Leads: {total_messages:,}")
    print(f"Average Messages per Lead: {total_messages / len(leads):.1f}")
    print("")
    
    # Hot leads breakdown
    if hot_leads:
        print("HOT LEADS (Top 5 by message count)")
        print("-" * 80)
        
        hot_leads_sorted = sorted(hot_leads, key=lambda x: x['message_count'], reverse=True)[:5]
        
        for lead in hot_leads_sorted:
            phone = lead['phone']
            messages = lead['message_count']
            score = lead['score_total']
            
            # Get actual conversations to verify
            conversations = conv_repo.get_by_phone(phone)
            actual_count = len(conversations)
            
            # Count user messages and Adam replies
            user_count = sum(1 for c in conversations if c.get('user_message') and str(c.get('user_message', '')).strip())
            adam_count = sum(1 for c in conversations if c.get('adam_reply') and str(c.get('adam_reply', '')).strip())
            exchanges = sum(1 for c in conversations 
                          if c.get('user_message') and str(c.get('user_message', '')).strip() 
                          and c.get('adam_reply') and str(c.get('adam_reply', '')).strip())
            
            status = "OK" if messages == actual_count else "MISMATCH"
            
            print(f"  {phone}")
            print(f"    Database: {messages} messages | Verified: {actual_count} | Status: [{status}]")
            print(f"    Breakdown: {exchanges} exchanges (User: {user_count}, Adam: {adam_count})")
            print(f"    Score: {score}/100")
            print("")
    
    # Warm leads sample
    if warm_leads:
        print("WARM LEADS (Sample of 3)")
        print("-" * 80)
        
        warm_sample = sorted(warm_leads, key=lambda x: x['message_count'], reverse=True)[:3]
        
        for lead in warm_sample:
            phone = lead['phone']
            messages = lead['message_count']
            score = lead['score_total']
            
            conversations = conv_repo.get_by_phone(phone)
            actual_count = len(conversations)
            
            user_count = sum(1 for c in conversations if c.get('user_message') and str(c.get('user_message', '')).strip())
            adam_count = sum(1 for c in conversations if c.get('adam_reply') and str(c.get('adam_reply', '')).strip())
            exchanges = sum(1 for c in conversations 
                          if c.get('user_message') and str(c.get('user_message', '')).strip() 
                          and c.get('adam_reply') and str(c.get('adam_reply', '')).strip())
            
            status = "OK" if messages == actual_count else "MISMATCH"
            
            print(f"  {phone}")
            print(f"    Database: {messages} messages | Verified: {actual_count} | Status: [{status}]")
            print(f"    Breakdown: {exchanges} exchanges (User: {user_count}, Adam: {adam_count})")
            print(f"    Score: {score}/100")
            print("")
    
    # Check for duplicates
    print("DUPLICATE CHECK")
    print("-" * 80)
    
    all_phones = conv_repo.db.execute_query(
        "SELECT phone, COUNT(*) as count FROM conversations GROUP BY phone"
    )
    
    total_records = sum(p['count'] for p in all_phones)
    unique_phones = len(all_phones)
    
    print(f"Total Records: {total_records:,}")
    print(f"Unique Phone Numbers: {unique_phones}")
    print(f"Average Records per Phone: {total_records / unique_phones:.1f}")
    print("")
    
    # Phone number format check
    print("PHONE NUMBER FORMAT CHECK")
    print("-" * 80)
    
    normalized_count = sum(1 for p in all_phones if p['phone'].startswith('+20'))
    print(f"Normalized Format (+20...): {normalized_count}/{unique_phones} ({100*normalized_count/unique_phones:.1f}%)")
    
    if normalized_count < unique_phones:
        print("")
        print("[WARNING] Some phone numbers are not normalized:")
        non_normalized = [p for p in all_phones if not p['phone'].startswith('+20')]
        for phone in non_normalized[:5]:  # Show first 5
            print(f"  - {phone['phone']} ({phone['count']} records)")
    
    print("")
    print("=" * 80)
    print("VALIDATION COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    validate_counts()

