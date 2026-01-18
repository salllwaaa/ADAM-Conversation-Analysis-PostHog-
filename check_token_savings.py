"""
Check token consumption history and savings
Shows run statistics to verify incremental processing is working
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import RunStatisticsRepository


def main():
    """Display token consumption analysis"""
    
    print("=" * 80)
    print("TOKEN CONSUMPTION HISTORY")
    print("=" * 80)
    print("")
    
    stats_repo = RunStatisticsRepository()
    all_runs = stats_repo.get_recent_runs(limit=10)
    
    if not all_runs:
        print("[INFO] No runs found in database yet.")
        print("       Run the analyzer to start tracking token consumption.")
        print("")
        return
    
    print(f"RECENT RUNS: (showing last {min(len(all_runs), 10)})")
    print("-" * 80)
    
    for run in all_runs:
        run_date = run['run_date'][:19]  # Trim microseconds
        date_range = f"{run['date_range_start']} to {run['date_range_end']}"
        
        print(f"Run #{run['id']} - {run_date}")
        print(f"  Date Range: {date_range}")
        print(f"  Leads: {run['new_leads_processed']}/{run['total_leads']} processed")
        print(f"  Messages: {run['total_messages_fetched']} fetched")
        print(f"  Tokens: {run['estimated_tokens_used']:,}")
        print(f"  Time: {run['execution_time_seconds']:.1f}s")
        
        # Calculate savings for this run
        if run['total_leads'] > 0:
            processing_pct = (run['new_leads_processed'] / run['total_leads'] * 100)
            if processing_pct < 100:
                print(f"  Savings: {100 - processing_pct:.1f}% of leads skipped!")
        
        print("")
    
    # Overall statistics
    print("=" * 80)
    print("OVERALL STATISTICS")
    print("=" * 80)
    print("")
    
    savings_stats = stats_repo.get_total_tokens_saved()
    
    print(f"Total Runs: {savings_stats['total_runs']}")
    print(f"Total Tokens Used: {savings_stats['total_tokens_used']:,}")
    print(f"Average per Run: {savings_stats['avg_tokens_per_run']:,.0f}")
    
    if savings_stats['total_runs'] > 1:
        print("")
        print(f"Estimated without Database: {savings_stats['estimated_without_db']:,}")
        print(f"Tokens Saved: {savings_stats['tokens_saved']:,}")
        print(f"Savings Percentage: {savings_stats['savings_percentage']}%")
    
    print("")
    
    # Incremental processing status
    if all_runs:
        recent_run = all_runs[0]  # Most recent
        
        print("=" * 80)
        print("INCREMENTAL PROCESSING STATUS")
        print("=" * 80)
        print("")
        
        if recent_run['new_leads_processed'] == 0:
            print("[EXCELLENT] Last run processed 0 leads - 100% savings!")
            print("")
            print("Your database is working perfectly. The system only processes")
            print("conversations when there are NEW messages from PostHog.")
        elif recent_run['new_leads_processed'] < recent_run['total_leads']:
            pct = (recent_run['new_leads_processed'] / recent_run['total_leads'] * 100)
            print(f"[GOOD] Last run processed {pct:.1f}% of leads")
            print("")
            print(f"The system processed {recent_run['new_leads_processed']} leads that had")
            print("new messages, and skipped the rest. This is normal behavior.")
        else:
            print("[INFO] Last run processed ALL leads")
            print("")
            print("This happens on:")
            print("  - First run after database creation")
            print("  - When the date range includes messages before last run")
            print("  - When processing_metadata was cleared")
            print("")
            print("NEXT RUN should show significant savings if no new messages appear.")
    
    print("")
    print("=" * 80)


if __name__ == "__main__":
    main()

