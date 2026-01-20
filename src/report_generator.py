"""
Report Generator - Clean HTML Dashboard and Excel exports
"""

import os
from datetime import datetime
from typing import Dict, List
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import REPORTS_DIR, LEAD_STAGES
from src.conversation import Conversation


class ReportGenerator:
    """Generate HTML dashboards and CSV reports"""
    
    def __init__(self, output_dir: str = None):
        self.output_dir = output_dir or REPORTS_DIR
    
    def _ensure_dir(self, path: str):
        """Ensure directory exists"""
        os.makedirs(path, exist_ok=True)
    
    def _get_report_dir(self, start_date: datetime, end_date: datetime) -> str:
        """Get report directory for date range"""
        date_str = f"{start_date.strftime('%Y%m%d')}_to_{end_date.strftime('%Y%m%d')}"
        report_dir = os.path.join(self.output_dir, date_str)
        self._ensure_dir(report_dir)
        return report_dir
    
    def generate_all(
        self,
        conversations: Dict[str, Conversation],
        start_date: datetime,
        end_date: datetime,
        summary_stats: dict
    ) -> Dict[str, str]:
        """Generate all reports and return file paths"""
        report_dir = self._get_report_dir(start_date, end_date)
        
        paths = {}
        
        # Generate Excel file with 4 sheets (one per stage)
        paths['excel'] = self._generate_excel_report(conversations, report_dir)
        
        # Generate HTML dashboard
        paths['dashboard'] = self._generate_html_dashboard(
            conversations, start_date, end_date, summary_stats, report_dir
        )
        
        return paths
    
    def _generate_excel_report(self, conversations: Dict[str, Conversation], report_dir: str) -> str:
        """Generate Excel file with 4 sheets (one per lead stage)"""
        filepath = os.path.join(report_dir, "leads_by_stage.xlsx")
        
        # Create workbook
        wb = Workbook()
        wb.remove(wb.active)  # Remove default sheet
        
        # Define stages and colors
        stages = {
            'HOT': {'color': 'E53935', 'leads': []},
            'WARM': {'color': 'FB8C00', 'leads': []},
            'NURTURE': {'color': '1E88E5', 'leads': []},
            'COLD': {'color': '757575', 'leads': []}
        }
        
        # Group leads by stage
        for conv in conversations.values():
            stage = conv.score.stage if conv.score else 'COLD'
            if stage in stages:
                stages[stage]['leads'].append(conv)
        
        # Create a sheet for each stage
        for stage_name, stage_data in stages.items():
            leads = sorted(stage_data['leads'], key=lambda c: c.score.total_score if c.score else 0, reverse=True)
            
            # Create sheet
            ws = wb.create_sheet(title=stage_name)
            
            # Header style
            header_fill = PatternFill(start_color=stage_data['color'], end_color=stage_data['color'], fill_type='solid')
            header_font = Font(bold=True, color='FFFFFF', size=11)
            
            # Headers
            headers = [
                "Phone", "Score", "Action Required", "Messages", "Exchanges",
                "Duration (min)", "First Contact", "Last Contact",
                "Budget", "Location", "Bedrooms", "Preferences",
                "Visit Requested", "Call Requested"
            ]
            
            for col_num, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col_num, value=header)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal='center', vertical='center')
            
            # Data rows
            for row_num, conv in enumerate(leads, 2):
                insights = conv.insights
                score = conv.score
                
                data = [
                    conv.phone,
                    score.total_score if score else 0,
                    score.stage_action if score else "N/A",
                    conv.message_count,
                    conv.actual_exchanges,
                    conv.session_duration_minutes,
                    conv.first_contact.strftime("%Y-%m-%d %H:%M") if conv.first_contact else "N/A",
                    conv.last_contact.strftime("%Y-%m-%d %H:%M") if conv.last_contact else "N/A",
                    insights.budget if insights else "",
                    insights.location if insights else "",
                    insights.bedrooms if insights else "",
                    ", ".join(insights.preferences) if insights and insights.preferences else "",
                    "Yes" if insights and insights.asked_for_visit else "No",
                    "Yes" if insights and insights.asked_for_call else "No"
                ]
                
                for col_num, value in enumerate(data, 1):
                    cell = ws.cell(row=row_num, column=col_num, value=value)
                    cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
            
            # Adjust column widths
            for col in ws.columns:
                max_length = 0
                column = col[0].column_letter
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column].width = adjusted_width
            
            # Freeze header row
            ws.freeze_panes = 'A2'
        
        # Save workbook
        wb.save(filepath)
        return filepath
    
    def _format_sources(self, conv: Conversation) -> str:
        """Format source information for display"""
        sources = conv.get_unique_sources()
        if not sources:
            return ""
        
        # Extract friendly names from URLs (e.g., "beta.adamproperties.ai" -> "beta")
        friendly_names = []
        for source in sources:
            if '://' in source:
                # Extract domain from URL
                domain = source.split('://')[1].split('/')[0]
                # Get the first part (subdomain or main domain)
                friendly_name = domain.split('.')[0]
            else:
                friendly_name = source
            friendly_names.append(friendly_name)
        
        sources_text = ', '.join(friendly_names)
        return f'<span class="sources-label">Sources: {sources_text}</span>'
    
    def _generate_html_dashboard(
        self,
        conversations: Dict[str, Conversation],
        start_date: datetime,
        end_date: datetime,
        summary_stats: dict,
        report_dir: str
    ) -> str:
        """Generate clean HTML dashboard"""
        filepath = os.path.join(report_dir, "dashboard.html")
        
        # Group by stage
        by_stage = {stage: [] for stage in LEAD_STAGES.keys()}
        for conv in conversations.values():
            stage = conv.score.stage if conv.score else "COLD"
            by_stage[stage].append(conv)
        
        # Sort each stage by score
        for stage in by_stage:
            by_stage[stage] = sorted(
                by_stage[stage],
                key=lambda c: c.score.total_score if c.score else 0,
                reverse=True
            )
        
        # Count totals
        total = len(conversations)
        hot_count = len(by_stage.get("HOT", []))
        warm_count = len(by_stage.get("WARM", []))
        nurture_count = len(by_stage.get("NURTURE", []))
        cold_count = len(by_stage.get("COLD", []))
        
        # Generate lead cards HTML
        def generate_lead_card(conv: Conversation) -> str:
            score = conv.score
            insights = conv.insights
            thread = conv.get_formatted_thread()
            
            # Build conversation HTML
            conv_html = []
            # Show LAST 30 messages (most recent) instead of first 20
            messages_to_show = thread[-30:] if len(thread) > 30 else thread
            for msg in messages_to_show:
                # Format source badge if client_app exists
                source_badge = ''
                if msg.get('client_app'):
                    # Extract friendly name from URL
                    source = msg['client_app']
                    if '://' in source:
                        domain = source.split('://')[1].split('/')[0]
                        friendly_name = domain.split('.')[0]
                    else:
                        friendly_name = source
                    source_badge = f'<span class="source-badge">{friendly_name}</span>'
                
                conv_html.append(f"""
                <div class="message">
                    <div class="msg-time">{msg['timestamp']} {source_badge}</div>
                    <div class="msg-user"><strong>User:</strong> {msg['user']}</div>
                    <div class="msg-adam"><strong>Adam:</strong> {msg['adam'][:300]}{'...' if len(msg['adam']) > 300 else ''}</div>
                </div>
                """)
            
            # Build insights HTML
            insights_items = []
            if insights:
                if insights.budget:
                    insights_items.append(f"<li><strong>Budget:</strong> {insights.budget}</li>")
                if insights.location:
                    insights_items.append(f"<li><strong>Location:</strong> {insights.location}</li>")
                if insights.bedrooms:
                    insights_items.append(f"<li><strong>Type:</strong> {insights.bedrooms}</li>")
                if insights.preferences:
                    insights_items.append(f"<li><strong>Preferences:</strong> {', '.join(insights.preferences)}</li>")
                if insights.asked_for_visit:
                    insights_items.append(f"<li><strong>Asked for Visit:</strong> Yes</li>")
                if insights.asked_for_call:
                    insights_items.append(f"<li><strong>Asked for Call:</strong> Yes</li>")
            
            insights_html = f"<ul class='insights-list'>{''.join(insights_items)}</ul>" if insights_items else "<p class='no-insights'>No specific insights extracted</p>"
            
            # Build score breakdown
            breakdown_html = ""
            if score and score.breakdown:
                breakdown_parts = []
                for k, v in score.breakdown.items():
                    if v > 0:
                        breakdown_parts.append(f"{k.title()}: {v}")
                breakdown_html = f"<div class='score-breakdown'>{' | '.join(breakdown_parts)}</div>"
            
            return f"""
            <div class="lead-card" style="border-left-color: {score.stage_color if score else '#757575'}">
                <div class="lead-header">
                    <div class="lead-phone">{conv.phone}</div>
                    <div class="lead-score" style="background: {score.stage_color if score else '#757575'}">{score.total_score if score else 0}</div>
                </div>
                <div class="lead-meta">
                    <span>{conv.message_count} messages</span>
                    <span>{conv.session_duration_minutes} min</span>
                    <span>First: {conv.first_contact.strftime('%b %d, %H:%M') if conv.first_contact else 'N/A'}</span>
                    <span>Last: {conv.last_contact.strftime('%b %d, %H:%M') if conv.last_contact else 'N/A'}</span>
                </div>
                <div class="lead-sources">
                    {self._format_sources(conv)}
                </div>
                <div class="lead-stage">
                    <span class="stage-badge" style="background: {score.stage_color if score else '#757575'}">{score.stage if score else 'N/A'}</span>
                    <span class="stage-action">{score.stage_action if score else ''}</span>
                </div>
                {breakdown_html}
                <div class="lead-insights">
                    <h4>Extracted Insights</h4>
                    {insights_html}
                </div>
                <div class="lead-conversation">
                    <h4>Conversation ({len(thread)} messages{f' - showing last {len(messages_to_show)}' if len(thread) > 30 else ''})</h4>
                    <div class="conversation-thread">
                        {''.join(conv_html)}
                    </div>
                </div>
            </div>
            """
        
        # Generate all cards by stage
        def generate_stage_section(stage_name: str, leads: List[Conversation], color: str) -> str:
            if not leads:
                return ""
            
            cards = [generate_lead_card(conv) for conv in leads[:50]]  # Limit to 50 per stage
            
            return f"""
            <section class="stage-section">
                <h2 class="stage-title" style="color: {color}">{stage_name} ({len(leads)})</h2>
                <div class="leads-grid">
                    {''.join(cards)}
                </div>
            </section>
            """
        
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Adam AI - Lead Analysis Dashboard</title>
    <style>
        :root {{
            --primary: #4A3C54;
            --sage: #578672;
            --hot: #E53935;
            --warm: #FB8C00;
            --nurture: #1E88E5;
            --cold: #757575;
            --bg: #F5F5F5;
            --white: #FFFFFF;
            --text: #333;
            --text-light: #666;
        }}
        
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        
        body {{
            font-family: 'Segoe UI', system-ui, sans-serif;
            background: var(--bg);
            color: var(--text);
            line-height: 1.6;
        }}
        
        .header {{
            background: linear-gradient(135deg, var(--primary), #6B5B7A);
            color: white;
            padding: 2rem;
            text-align: center;
        }}
        
        .header h1 {{ font-size: 1.8rem; margin-bottom: 0.5rem; }}
        .header p {{ opacity: 0.9; font-size: 0.95rem; }}
        
        .container {{ max-width: 1400px; margin: 0 auto; padding: 1.5rem; }}
        
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 1rem;
            margin-bottom: 2rem;
        }}
        
        .stat-card {{
            background: var(--white);
            border-radius: 10px;
            padding: 1.25rem;
            text-align: center;
            box-shadow: 0 2px 6px rgba(0,0,0,0.08);
        }}
        
        .stat-card.hot {{ border-top: 4px solid var(--hot); }}
        .stat-card.warm {{ border-top: 4px solid var(--warm); }}
        .stat-card.nurture {{ border-top: 4px solid var(--nurture); }}
        .stat-card.cold {{ border-top: 4px solid var(--cold); }}
        .stat-card.total {{ border-top: 4px solid var(--sage); }}
        
        .stat-value {{ font-size: 2rem; font-weight: 700; }}
        .stat-card.hot .stat-value {{ color: var(--hot); }}
        .stat-card.warm .stat-value {{ color: var(--warm); }}
        .stat-card.nurture .stat-value {{ color: var(--nurture); }}
        .stat-card.cold .stat-value {{ color: var(--cold); }}
        .stat-card.total .stat-value {{ color: var(--sage); }}
        
        .stat-label {{ color: var(--text-light); font-size: 0.85rem; text-transform: uppercase; }}
        
        .stage-section {{ margin-bottom: 2rem; }}
        .stage-title {{ font-size: 1.3rem; margin-bottom: 1rem; padding-bottom: 0.5rem; border-bottom: 2px solid currentColor; }}
        
        .leads-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(400px, 1fr)); gap: 1.5rem; }}
        
        .lead-card {{
            background: var(--white);
            border-radius: 10px;
            padding: 1.25rem;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
            border-left: 5px solid;
        }}
        
        .lead-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem; }}
        .lead-phone {{ font-size: 1.1rem; font-weight: 600; font-family: monospace; }}
        .lead-score {{ color: white; font-weight: 700; padding: 0.25rem 0.75rem; border-radius: 20px; font-size: 0.9rem; }}
        
        .lead-meta {{ display: flex; gap: 1rem; flex-wrap: wrap; font-size: 0.85rem; color: var(--text-light); margin-bottom: 0.75rem; }}
        
        .lead-stage {{ margin-bottom: 0.75rem; }}
        .stage-badge {{ color: white; padding: 0.2rem 0.6rem; border-radius: 4px; font-size: 0.75rem; font-weight: 600; }}
        .stage-action {{ font-size: 0.85rem; color: var(--text-light); margin-left: 0.5rem; }}
        
        .score-breakdown {{ font-size: 0.75rem; color: var(--text-light); background: #f9f9f9; padding: 0.5rem; border-radius: 4px; margin-bottom: 0.75rem; }}
        
        .lead-insights h4, .lead-conversation h4 {{ font-size: 0.9rem; color: var(--primary); margin-bottom: 0.5rem; border-bottom: 1px solid #eee; padding-bottom: 0.25rem; }}
        
        .insights-list {{ list-style: none; font-size: 0.85rem; }}
        .insights-list li {{ padding: 0.25rem 0; }}
        .no-insights {{ font-size: 0.85rem; color: var(--text-light); font-style: italic; }}
        
        .lead-conversation {{ margin-top: 1rem; }}
        .conversation-thread {{ max-height: 400px; overflow-y: auto; border: 1px solid #eee; border-radius: 6px; padding: 0.75rem; background: #fafafa; }}
        
        .message {{ padding: 0.5rem 0; border-bottom: 1px solid #eee; }}
        .message:last-child {{ border-bottom: none; }}
        .msg-time {{ font-size: 0.75rem; color: var(--text-light); }}
        .msg-user {{ margin: 0.25rem 0; }}
        .msg-adam {{ color: var(--text-light); font-size: 0.9rem; }}
        
        .source-badge {{
            background: #e3f2fd;
            color: #1976d2;
            padding: 2px 6px;
            border-radius: 3px;
            font-size: 0.7rem;
            margin-left: 8px;
            font-weight: 500;
        }}
        
        .lead-sources {{
            margin-bottom: 0.75rem;
            font-size: 0.85rem;
        }}
        
        .sources-label {{
            background: #f0f4f8;
            color: #455a64;
            padding: 0.25rem 0.5rem;
            border-radius: 4px;
            font-size: 0.8rem;
            font-weight: 500;
        }}
        
        .footer {{ text-align: center; padding: 2rem; color: var(--text-light); font-size: 0.85rem; }}
        
        @media (max-width: 768px) {{
            .leads-grid {{ grid-template-columns: 1fr; }}
            .stats-grid {{ grid-template-columns: repeat(2, 1fr); }}
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Adam AI - Lead Analysis Dashboard</h1>
        <p>{start_date.strftime('%B %d, %Y')} - {end_date.strftime('%B %d, %Y')} | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
    </div>
    
    <div class="container">
        <div class="stats-grid">
            <div class="stat-card total">
                <div class="stat-value">{total}</div>
                <div class="stat-label">Total Leads</div>
            </div>
            <div class="stat-card hot">
                <div class="stat-value">{hot_count}</div>
                <div class="stat-label">Hot</div>
            </div>
            <div class="stat-card warm">
                <div class="stat-value">{warm_count}</div>
                <div class="stat-label">Warm</div>
            </div>
            <div class="stat-card nurture">
                <div class="stat-value">{nurture_count}</div>
                <div class="stat-label">Nurture</div>
            </div>
            <div class="stat-card cold">
                <div class="stat-value">{cold_count}</div>
                <div class="stat-label">Cold</div>
            </div>
        </div>
        
        {generate_stage_section("HOT LEADS", by_stage.get("HOT", []), LEAD_STAGES["HOT"]["color"])}
        {generate_stage_section("WARM LEADS", by_stage.get("WARM", []), LEAD_STAGES["WARM"]["color"])}
        {generate_stage_section("NURTURE LEADS", by_stage.get("NURTURE", []), LEAD_STAGES["NURTURE"]["color"])}
        {generate_stage_section("COLD LEADS", by_stage.get("COLD", []), LEAD_STAGES["COLD"]["color"])}
    </div>
    
    <div class="footer">
        <p>Data from PostHog | {summary_stats.get('total_messages', 0)} messages from {summary_stats.get('unique_users', 0)} users</p>
    </div>
</body>
</html>
        """
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        
        return filepath


if __name__ == "__main__":
    print("Report generator ready. Run main.py to generate reports.")


