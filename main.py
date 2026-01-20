"""
Adam Conversation Analyzer - Main CLI Entry Point

Usage:
    python main.py                          # Last 7 days (default)
    python main.py --days 14                # Last 14 days
    python main.py --start 2026-01-01 --end 2026-01-15   # Custom range
    python main.py --clear-cache            # Clear cached data
"""

import argparse
import sys
import time
from datetime import datetime, timedelta

# Add project root to path
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import get_default_date_range, USE_DATABASE
from src.posthog_client import PostHogClient
from src.conversation import ConversationBuilder
from src.insight_extractor import InsightExtractor
from src.lead_scorer import LeadScorer
from src.report_generator import ReportGenerator
from src.data_sync import get_data_sync
from src.token_tracker import get_tracker


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Adam AI Conversation Analyzer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Analyze last 7 days
  python main.py --days 14          # Analyze last 14 days
  python main.py --start 2026-01-09 --end 2026-01-16
  python main.py --clear-cache      # Clear API cache
        """
    )
    
    parser.add_argument(
        '--days', type=int, default=7,
        help='Number of days to analyze (default: 7)'
    )
    
    parser.add_argument(
        '--start', type=str,
        help='Start date (YYYY-MM-DD)'
    )
    
    parser.add_argument(
        '--end', type=str,
        help='End date (YYYY-MM-DD)'
    )
    
    parser.add_argument(
        '--clear-cache', action='store_true',
        help='Clear cached data before running'
    )
    
    return parser.parse_args()


def print_header():
    """Print welcome header"""
    print("")
    print("=" * 60)
    print("  ADAM AI - Conversation Analyzer v2.0")
    print("  Extract insights, score leads, generate reports")
    print("=" * 60)
    print("")


def print_step(step: int, total: int, message: str):
    """Print step progress"""
    print(f"[{step}/{total}] {message}")


def estimate_tokens(conversations_processed: int, total_messages: int) -> int:
    """
    Estimate token consumption for the run
    
    Simple estimation:
    - ~100 tokens per conversation for insight extraction
    - ~50 tokens per conversation for scoring
    - ~10 tokens per message for processing
    """
    insight_tokens = conversations_processed * 100
    scoring_tokens = conversations_processed * 50
    message_tokens = total_messages * 10
    
    return insight_tokens + scoring_tokens + message_tokens


def main():
    """Main entry point"""
    args = parse_args()
    print_header()
    
    # Start timing
    start_time = time.time()
    
    # Determine date range
    if args.start and args.end:
        try:
            start_date = datetime.strptime(args.start, '%Y-%m-%d')
            end_date = datetime.strptime(args.end, '%Y-%m-%d')
        except ValueError:
            print("[ERROR] Invalid date format. Use YYYY-MM-DD")
            return 1
    else:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=args.days)
    
    print(f"Date Range: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    
    # Check database status
    data_sync = get_data_sync()
    db_available = USE_DATABASE and data_sync.check_database_available()
    
    if USE_DATABASE:
        if db_available:
            print("[DB] Database connected - using incremental processing")
            db_stats = data_sync.get_stats()
            print(f"[DB] Current data: {db_stats.get('conversations', 0)} conversations, {db_stats.get('lead_analysis', 0)} analyzed leads")
        else:
            print("[DB] WARNING: Database not available - falling back to cache mode")
            print("[DB] Start database with: docker-compose up -d")
    
    print("")
    
    # Initialize token tracker
    tracker = get_tracker()
    tracker.start()
    
    try:
        # Step 1: Initialize client
        print_step(1, 6, "Connecting to PostHog...")
        client = PostHogClient()
        
        if args.clear_cache:
            client.clear_cache()
            print("    [OK] Cache cleared")
        
        # Get summary stats
        stats = client.get_summary_stats(start_date, end_date)
        print(f"    [OK] Found {stats.get('unique_users', 0)} users, {stats.get('total_messages', 0)} messages")
        
        # Step 2: Fetch and sync data
        print_step(2, 6, "Fetching NEW conversation data from PostHog...")
        
        conversations_raw = client.get_conversations(start_date, end_date)
        print(f"    [OK] {len(conversations_raw)} conversation records (from {start_date} to {end_date})")
        
        evaluations_raw = client.get_evaluations(start_date, end_date)
        print(f"    [OK] {len(evaluations_raw)} evaluation records")
        
        conversions_raw = client.get_conversion_events(start_date, end_date)
        print(f"    [OK] {len(conversions_raw)} conversion events")
        
        # Fetch message sources (client_app from wa_message_received events)
        message_sources_raw = client.get_message_sources(start_date, end_date)
        print(f"    [OK] {len(message_sources_raw)} message source records")
        
        # Join client_app with conversations by phone and fuzzy timestamp match
        # Group sources by phone
        from dateutil import parser as date_parser
        sources_by_phone = {}
        for source in message_sources_raw:
            phone = source.get('phone')
            if phone and source.get('client_app'):
                if phone not in sources_by_phone:
                    sources_by_phone[phone] = []
                sources_by_phone[phone].append(source)
        
        # Enrich conversations with client_app (match by phone + closest timestamp within 10 seconds)
        enriched_count = 0
        for conv in conversations_raw:
            phone = conv.get('phone')
            conv_time = conv.get('timestamp')
            
            if phone in sources_by_phone and conv_time:
                try:
                    conv_dt = date_parser.parse(conv_time) if isinstance(conv_time, str) else conv_time
                    
                    # Find closest source within 10 seconds
                    best_match = None
                    min_diff = float('inf')
                    
                    for source in sources_by_phone[phone]:
                        source_time = source.get('timestamp')
                        if source_time:
                            source_dt = date_parser.parse(source_time) if isinstance(source_time, str) else source_time
                            diff = abs((conv_dt - source_dt).total_seconds())
                            
                            if diff < 10 and diff < min_diff:  # Within 10 seconds
                                min_diff = diff
                                best_match = source
                    
                    if best_match:
                        conv['client_app'] = best_match.get('client_app')
                        enriched_count += 1
                except:
                    pass  # Skip if timestamp parsing fails
        
        print(f"    [OK] Enriched {enriched_count} conversations with client_app data")
        
        # Sync to database if available
        if db_available:
            print_step(2.5, 6, "Syncing data to database...")
            conv_count, eval_count, event_count = data_sync.sync_raw_data(
                conversations_raw, evaluations_raw, conversions_raw
            )
            print(f"    [OK] Synced {conv_count} conversations, {eval_count} evaluations, {event_count} events")
        
        # Step 3: Build conversations (incremental mode if DB available)
        print_step(3, 6, "Building conversation objects...")
        
        if db_available:
            # Get phones needing processing
            phones_to_process = data_sync.get_phones_needing_processing()
            print(f"    [OK] {len(phones_to_process)} leads need processing (incremental mode)")
            
            # Build conversations from database (complete history for accurate analysis)
            conversations = {}
            for phone in phones_to_process:
                db_data = data_sync.load_conversation_data_from_db(phone)  # Load complete history
                conversations[phone] = ConversationBuilder.build_from_db_data(db_data)
            
            print(f"    [OK] Processing {len(conversations)} new/updated leads (with complete history)")
        else:
            # Fallback: build from raw data (old behavior)
            conversations = ConversationBuilder.build_from_raw_data(
                conversations_raw, evaluations_raw, conversions_raw
            )
            print(f"    [OK] {len(conversations)} unique leads (full processing)")
        
        # Step 4: Extract insights
        print_step(4, 6, "Extracting insights from conversations...")
        extractor = InsightExtractor()
        conversations = extractor.extract_all(conversations)
        
        # Track token usage for insight extraction
        for phone, conv in conversations.items():
            tracker.track_conversation(conv.message_count)
            if conv.insights:
                tracker.track_insight_extraction()
        
        tracker.track_lead_scoring()  # One scoring operation for all leads
        
        # Count insights found
        budget_count = sum(1 for c in conversations.values() if c.insights and c.insights.budget)
        location_count = sum(1 for c in conversations.values() if c.insights and c.insights.location)
        visit_count = sum(1 for c in conversations.values() if c.insights and c.insights.asked_for_visit)
        
        print(f"    [OK] Budget mentioned: {budget_count} leads")
        print(f"    [OK] Location specified: {location_count} leads")
        print(f"    [OK] Visit requested: {visit_count} leads")
        
        # Step 5: Score leads
        print_step(5, 6, "Scoring leads...")
        scorer = LeadScorer()
        conversations = scorer.score_all(conversations)
        
        # Save to database if available
        if db_available:
            print("    [DB] Saving analysis results to database...")
            saved_count = 0
            for phone, conv in conversations.items():
                if conv.insights and conv.score:
                    # Prepare insights dict
                    insights_dict = conv.insights.to_dict()
                    
                    # Prepare score dict
                    score_dict = {
                        'total_score': conv.score.total_score,
                        'stage': conv.score.stage,
                        'priority': 1 if conv.score.stage == 'HOT' else 
                                   2 if conv.score.stage == 'WARM' else 
                                   3 if conv.score.stage == 'NURTURE' else 4,
                        **conv.score.breakdown
                    }
                    
                    # Save to database
                    success = data_sync.save_lead_analysis(
                        phone=phone,
                        insights=insights_dict,
                        score=score_dict,
                        message_count=conv.message_count,
                        first_message_at=conv.first_contact,
                        last_message_at=conv.last_contact
                    )
                    
                    if success:
                        saved_count += 1
            
            print(f"    [OK] Saved {saved_count} lead analyses to database")
        
        # Count by stage (from processed conversations)
        by_stage = {"HOT": 0, "WARM": 0, "NURTURE": 0, "COLD": 0}
        for conv in conversations.values():
            if conv.score:
                by_stage[conv.score.stage] = by_stage.get(conv.score.stage, 0) + 1
        
        print(f"    [OK] Lead distribution (newly processed):")
        print(f"        HOT: {by_stage['HOT']} (immediate action)")
        print(f"        WARM: {by_stage['WARM']} (24-48 hr follow-up)")
        print(f"        NURTURE: {by_stage['NURTURE']} (drip campaign)")
        print(f"        COLD: {by_stage['COLD']} (passive)")
        
        # Step 6: Generate reports (filtered by display date range)
        print_step(6, 6, "Generating reports...")
        
        # Determine display date range (use start_date for filtering dashboard)
        # This filters what's SHOWN, not what's FETCHED
        display_start = start_date.strftime('%Y-%m-%d')
        
        # If database available, load leads with messages in display range
        if db_available:
            print(f"    [DB] Loading leads from database (showing messages from {display_start} onwards)...")
            all_leads_data = data_sync.get_all_analyzed_leads(start_date=display_start, end_date=None)
            
            # Convert database records back to Conversation objects
            all_conversations = {}
            for lead_data in all_leads_data:
                phone = lead_data['phone']
                
                # Load conversation data from DB (filtered to display range)
                db_data = data_sync.load_conversation_data_from_db(phone, start_date=display_start, end_date=None)
                conv = ConversationBuilder.build_from_db_data(db_data)
                
                # Skip if no messages
                if not conv.messages:
                    continue
                
                # Restore insights from database
                if lead_data.get('insights'):
                    from src.conversation import ConversationInsights
                    insights_dict = lead_data['insights']
                    conv.insights = ConversationInsights(
                        budget=insights_dict.get('budget'),
                        budget_amount=insights_dict.get('budget_amount'),
                        location=insights_dict.get('location'),
                        bedrooms=insights_dict.get('bedrooms'),
                        family_size=insights_dict.get('family_size'),
                        preferences=insights_dict.get('preferences', '').split(', ') if insights_dict.get('preferences') else [],
                        specificity=insights_dict.get('specificity', 'Low'),
                        asked_for_visit=insights_dict.get('asked_for_visit', False),
                        asked_for_call=insights_dict.get('asked_for_call', False)
                    )
                
                # Restore score from database
                from src.conversation import LeadScore
                from config.settings import LEAD_STAGES
                stage = lead_data.get('stage', 'COLD')
                stage_config = LEAD_STAGES.get(stage, LEAD_STAGES['COLD'])
                
                conv.score = LeadScore(
                    total_score=lead_data.get('score_total', 0),
                    stage=stage,
                    stage_color=stage_config['color'],
                    stage_action=stage_config['action'],
                    breakdown={
                        'engagement': lead_data.get('score_engagement', 0),
                        'specificity': lead_data.get('score_specificity', 0),
                        'budget': lead_data.get('score_budget', 0),
                        'location': lead_data.get('score_location', 0),
                        'visit': lead_data.get('score_visit', 0),
                        'recency': lead_data.get('score_recency', 0),
                        'conversion': lead_data.get('score_conversion', 0)
                    }
                )
                
                all_conversations[phone] = conv
            
            print(f"    [OK] Loaded {len(all_conversations)} total leads from database")
            conversations_for_report = all_conversations
        else:
            conversations_for_report = conversations
        
        generator = ReportGenerator()
        paths = generator.generate_all(conversations_for_report, start_date, end_date, stats)
        
        print(f"    [OK] Excel Report: {paths['excel']}")
        print(f"    [OK] HTML Dashboard: {paths['dashboard']}")
        
        # Calculate execution time
        execution_time = time.time() - start_time
        
        # Estimate token consumption
        total_messages_processed = sum(len(c.messages) for c in conversations.values())
        estimated_tokens = estimate_tokens(len(conversations), total_messages_processed)
        
        # Count by stage from report data
        report_by_stage = {"HOT": 0, "WARM": 0, "NURTURE": 0, "COLD": 0}
        for conv in conversations_for_report.values():
            if conv.score:
                report_by_stage[conv.score.stage] = report_by_stage.get(conv.score.stage, 0) + 1
        
        # Save run statistics to database
        if db_available:
            from database import RunStatisticsRepository
            run_stats_repo = RunStatisticsRepository()
            
            run_stats = {
                'date_range_start': start_date.strftime('%Y-%m-%d'),
                'date_range_end': end_date.strftime('%Y-%m-%d'),
                'total_leads': len(conversations_for_report),
                'new_leads_processed': len(conversations),
                'existing_leads_loaded': len(conversations_for_report) - len(conversations),
                'total_messages_fetched': len(conversations_raw),
                'new_messages_stored': conv_count if db_available else 0,
                'estimated_tokens_used': estimated_tokens,
                'hot_leads': report_by_stage['HOT'],
                'warm_leads': report_by_stage['WARM'],
                'nurture_leads': report_by_stage['NURTURE'],
                'cold_leads': report_by_stage['COLD'],
                'execution_time_seconds': round(execution_time, 2)
            }
            
            run_stats_repo.save_run_stats(run_stats)
            
            # Get savings statistics
            savings = run_stats_repo.get_total_tokens_saved()
        
        # Summary
        print("")
        print("=" * 60)
        print("ANALYSIS COMPLETE")
        print("=" * 60)
        print("")
        
        if db_available:
            print(f"Fetched from PostHog: {len(conversations_raw)} new messages ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')})")
            print(f"Leads reprocessed: {len(conversations)}")
            print(f"Total leads in dashboard: {len(conversations_for_report)} (messages from {start_date.strftime('%Y-%m-%d')} onwards)")
            print("")
        else:
            print(f"Total leads analyzed: {len(conversations)}")
            print("")
        
        print(f"Hot leads (action required): {report_by_stage['HOT']}")
        print(f"Warm leads (follow-up soon): {report_by_stage['WARM']}")
        print("")
        
        # Token consumption info
        print("-" * 60)
        print("TOKEN CONSUMPTION")
        print("-" * 60)
        print(f"Estimated tokens used this run: ~{estimated_tokens:,}")
        
        if db_available and savings['total_runs'] > 1:
            print(f"Total tokens used (all runs): ~{int(savings['total_tokens_used']):,}")
            print(f"Estimated without database: ~{int(savings['estimated_without_db']):,}")
            print(f"Tokens saved: ~{int(savings['tokens_saved']):,} ({savings['savings_percentage']}%)")
            print(f"Average per run: ~{int(savings['avg_tokens_per_run']):,}")
        
        print("")
        print(f"Execution time: {round(execution_time, 1)} seconds")
        print("")
        print(f"Open the dashboard: {paths['dashboard']}")
        print("")
        
        # Show top hot leads
        hot_leads = [c for c in conversations_for_report.values() if c.score and c.score.stage == "HOT"]
        if hot_leads:
            print("[HOT LEADS - Immediate Action Required]")
            print("-" * 40)
            for lead in sorted(hot_leads, key=lambda x: x.score.total_score, reverse=True)[:5]:
                insights = lead.insights
                print(f"  {lead.phone}")
                print(f"    Score: {lead.score.total_score} | Exchanges: {lead.actual_exchanges} (User: {lead.user_message_count}, Adam: {lead.adam_message_count})")
                if insights and insights.budget:
                    print(f"    Budget: {insights.budget}")
                if insights and insights.location:
                    print(f"    Location: {insights.location}")
                print("")
        
        # Stop tracker and show token report
        tracker.stop()
        
        # Get total conversations in database for savings calculation
        total_in_db = len(conversations_for_report) if db_available else len(conversations)
        tracker.print_report(total_conversations_in_db=total_in_db)
        
        return 0
        
    except Exception as e:
        print(f"\n[ERROR] {str(e)}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
