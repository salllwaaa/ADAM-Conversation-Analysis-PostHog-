# Adam Conversation Analyzer

AI-powered conversation analysis tool for lead qualification and scoring from PostHog data.

## 🎯 Features

- 🤖 **AI-Powered Insights** - Automatically extracts budget, location, preferences from conversations
- 📊 **Lead Scoring** - Intelligent 0-100 scoring system
- 🎯 **Stage Classification** - HOT, WARM, NURTURE, COLD categorization
- 💾 **Smart Database** - SQLite-based incremental processing (60%+ token savings!)
- 📈 **Excel Reports** - 4 sheets (one per stage) with complete lead data
- 🎨 **Interactive Dashboard** - Beautiful HTML dashboard with conversation history
- 🔄 **Phone Normalization** - Unified format for accurate tracking
- ⚡ **Incremental Updates** - Processes only new messages (near-zero tokens on subsequent runs)

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file in the project root (copy from `ENV_TEMPLATE`):

```env
POSTHOG_HOST=https://eu.posthog.com
POSTHOG_PROJECT_ID=your_project_id
POSTHOG_API_KEY=your_api_key_here

USE_DATABASE=true
DB_DIR=database
DB_NAME=adam_conversations.db
```

### 3. Run Analyzer

```bash
python main.py --start 2026-01-01 --end 2026-01-18
```

### 4. View Reports

Your reports will be in `reports/YYYYMMDD_to_YYYYMMDD/`:
- **`leads_by_stage.xlsx`** - Excel file with 4 sheets (HOT/WARM/NURTURE/COLD)
- **`dashboard.html`** - Interactive HTML dashboard

## 📊 Report Structure

### Excel File Sheets

| Sheet | Description | Color |
|-------|-------------|-------|
| **HOT** | Immediate action leads (70-100 score) | 🔴 Red |
| **WARM** | 24-48hr follow-up (45-69 score) | 🟠 Orange |
| **NURTURE** | Drip campaign (25-44 score) | 🔵 Blue |
| **COLD** | Passive/inactive (0-24 score) | ⚫ Gray |

### Dashboard Features

- Visual lead cards with color-coded stages
- Lead quality scores (0-100)
- First & last contact dates
- Extracted insights (budget, location, bedrooms, preferences)
- Last 30 messages per conversation
- Complete conversation timeline

## 💰 Token Savings

### How It Works

The system uses SQLite database to track processed conversations:

**First Run:**
- Fetches all conversations from PostHog
- Processes all leads
- Builds complete database
- **Tokens Used:** ~78,000

**Subsequent Runs:**
- Fetches only NEW messages
- Processes only updated leads (usually 0-3)
- Loads existing data from database
- **Tokens Used:** 0-500 (95-100% savings!)

### Real Results

```
Total Runs: 11
Total Tokens Used: 313,240
Without Database: 861,520 tokens
Tokens Saved: 548,280 (63.6% savings!)
```

## 📅 Daily Usage

Run this command daily to stay updated:

```bash
python main.py --start 2026-01-01 --end 2026-01-18
```

**What happens:**
1. Fetches NEW messages from PostHog (only new ones!)
2. Updates database (preserves all history)
3. Processes only leads with new messages
4. Generates updated reports

**Expected:**
- Time: 2-3 seconds
- Tokens: 0-500 (when no new leads)
- Savings: 95-100%

## 🛠️ Utility Scripts

### Check Token Savings
```bash
python check_token_savings.py
```
Shows run history and savings percentage.

### Verify Data Accuracy
```bash
python verify_complete_data.py 2026-01-01 2026-01-18
```
Compares PostHog vs Database (should show 100% match).

### Query Specific Lead
```bash
python query_phone.py 01060538969
```
Shows complete conversation history for a phone number.

### Validate Message Counts
```bash
python validate_message_counts.py
```
Verifies message count accuracy for all leads.

## 📁 Project Structure

```
Adam Conversation Analysis/
├── main.py                     # Main analyzer script
├── requirements.txt            # Python dependencies
├── .env                        # Environment variables (not in git)
├── ENV_TEMPLATE                # Template for .env file
│
├── config/                     # Configuration
│   └── settings.py            # PostHog API, database settings
│
├── database/                   # SQLite database
│   ├── adam_conversations.db  # All conversation data
│   └── *.py                   # Database repositories
│
├── src/                        # Core application code
│   ├── conversation.py        # Data models
│   ├── posthog_client.py      # PostHog API client
│   ├── insight_extractor.py   # Extract insights from text
│   ├── lead_scorer.py         # Score leads (0-100)
│   ├── report_generator.py    # Generate Excel & HTML
│   └── data_sync.py           # Database sync logic
│
├── reports/                    # Generated reports
│   └── YYYYMMDD_to_YYYYMMDD/ # Date-stamped folders
│       ├── leads_by_stage.xlsx # Excel (4 sheets)
│       └── dashboard.html      # Interactive dashboard
│
└── Utility Scripts:
    ├── check_token_savings.py
    ├── verify_complete_data.py
    ├── validate_message_counts.py
    └── query_phone.py
```

## 📖 Documentation

- **[FINAL_GUIDE.md](FINAL_GUIDE.md)** - Complete production guide
- **[HOW_TO_USE.md](HOW_TO_USE.md)** - Quick reference
- **[PRODUCTION_READY_SUMMARY.md](PRODUCTION_READY_SUMMARY.md)** - Production checklist

## 🔐 Security

- **Never commit `.env` file** - Contains sensitive API keys
- **`.gitignore` configured** - Excludes sensitive files automatically
- **Database excluded** - `.db` files not pushed to repo
- **Reports excluded** - Generated files stay local

## 🎯 Lead Scoring System

Leads are scored on a 0-100 scale based on:

| Factor | Weight | Description |
|--------|--------|-------------|
| Engagement | 20 | Message count and interaction depth |
| Specificity | 20 | How detailed their questions are |
| Budget | 15 | Explicit budget mentioned |
| Location | 10 | Specific area of interest |
| Visit/Call | 15 | Requested site visit or callback |
| Recency | 10 | How recent the conversation |
| Conversion | 10 | Brochure sent, appointment booked, etc. |

## 📊 Stage Thresholds

- **HOT** (70-100): Immediate follow-up within hours
- **WARM** (45-69): Follow up within 24-48 hours
- **NURTURE** (25-44): Add to drip campaign
- **COLD** (0-24): Low priority, passive nurture

## 🚨 Troubleshooting

### "Please set POSTHOG_PROJECT_ID and POSTHOG_API_KEY"
- Create `.env` file from `ENV_TEMPLATE`
- Add your PostHog credentials

### Token savings not working
```bash
python check_token_savings.py
```
Should show "[EXCELLENT] Last run processed 0 leads - 100% savings!"

### Message counts seem wrong
```bash
python validate_message_counts.py
```
All should show [OK] status.

### Missing recent messages
```bash
python verify_complete_data.py 2026-01-01 2026-01-18
```
Should show 100% match with PostHog.

## 💡 Best Practices

1. **Run Daily** - Minimal tokens, maximum savings
2. **Keep Same Start Date** - Consistent view (e.g., always 2026-01-01)
3. **Backup Database** - Copy `database/adam_conversations.db` regularly
4. **Review HOT Leads First** - Prioritize immediate action items
5. **Check Token Savings** - Monitor with `check_token_savings.py`

## 📝 License

Private project for Adam AI conversation analysis.

## 🙏 Credits

Built with:
- Python 3.x
- PostHog API
- SQLite
- OpenPyXL (Excel generation)
- Requests

---

**Need help?** Check the [FINAL_GUIDE.md](FINAL_GUIDE.md) for complete instructions.
