"""
Adam Conversation Analyzer - Configuration Settings
"""

import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# =============================================================================
# Database Configuration (SQLite)
# =============================================================================
USE_DATABASE = os.getenv('USE_DATABASE', 'true').lower() == 'true'
DB_DIR = os.getenv('DB_DIR', 'database')
DB_NAME = os.getenv('DB_NAME', 'adam_conversations.db')

# =============================================================================
# PostHog Configuration
# =============================================================================
POSTHOG_HOST = os.getenv('POSTHOG_HOST', "https://eu.posthog.com")
POSTHOG_PROJECT_ID = os.getenv('POSTHOG_PROJECT_ID')
POSTHOG_API_KEY = os.getenv('POSTHOG_API_KEY')

# Validate required environment variables
if not POSTHOG_PROJECT_ID or not POSTHOG_API_KEY:
    raise ValueError("Please set POSTHOG_PROJECT_ID and POSTHOG_API_KEY in your .env file")

# =============================================================================
# Event Names (from PostHog)
# =============================================================================
EVENTS = {
    "MESSAGE_HISTORY": "message_history",
    "EVALUATIONS": "Evaluations",
    "WA_MESSAGE_RECEIVED": "wa_message_received",
    "WA_MESSAGE_SENT": "wa_message_sent",
    "APPOINTMENT_BOOKED": "appointment_booked",
    "SEND_BROCHURE": "send_brochure",
    "SITE_VISIT": "site_visit",
    "HUMAN_HANDOVER": "human_handover",
    "LEAD_ACTIVATION": "wa_lead_activation_sent",
}

# =============================================================================
# Date Range Settings
# =============================================================================
def get_default_date_range():
    """Default: Last 7 days"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)
    return start_date, end_date

# =============================================================================
# Lead Scoring Weights (Total: 100 points)
# =============================================================================
SCORING_WEIGHTS = {
    "engagement": 20,        # Message count engagement
    "specificity": 20,       # How detailed questions are
    "budget_mentioned": 15,  # Explicit budget mentioned
    "location_interest": 10, # Specific area mentioned
    "visit_call_request": 15,# Asked for visit or call
    "recency": 10,           # How recent the conversation
    "conversion_events": 10, # Brochure sent, appointment, etc.
}

# =============================================================================
# Lead Stages
# =============================================================================
LEAD_STAGES = {
    "HOT": {
        "min_score": 70,
        "max_score": 100,
        "color": "#E53935",
        "label": "HOT",
        "action": "Immediate follow-up (within hours)",
        "priority": 1,
    },
    "WARM": {
        "min_score": 45,
        "max_score": 69,
        "color": "#FB8C00",
        "label": "WARM",
        "action": "Follow up within 24-48 hours",
        "priority": 2,
    },
    "NURTURE": {
        "min_score": 25,
        "max_score": 44,
        "color": "#1E88E5",
        "label": "NURTURE",
        "action": "Add to drip campaign",
        "priority": 3,
    },
    "COLD": {
        "min_score": 0,
        "max_score": 24,
        "color": "#757575",
        "label": "COLD",
        "action": "Low priority, passive nurture",
        "priority": 4,
    },
}

# =============================================================================
# Known Locations in Egypt Real Estate Market
# =============================================================================
KNOWN_LOCATIONS = [
    # Greater Cairo
    "6th of october", "6 october", "sheikh zayed", "new cairo", "cairo",
    "fifth settlement", "5th settlement", "madinaty", "rehab", "el rehab",
    "new capital", "new administrative capital", "mostakbal city", "badr city",
    "shorouk", "el shorouk", "obour", "el obour", "heliopolis",
    # North Coast
    "north coast", "sahel", "marina", "alamein", "el alamein", "ras el hikma",
    "sidi abdel rahman", "hacienda", "fouka", "ras sedr",
    # Red Sea
    "ain sokhna", "sokhna", "hurghada", "gouna", "el gouna", "sharm",
    # Delta & Others
    "alexandria", "alex", "mansoura", "tanta",
]

# =============================================================================
# Keywords for Insight Extraction
# =============================================================================
INSIGHT_KEYWORDS = {
    "budget": [
        "million", "مليون", "egp", "جنيه", "budget", "ميزانية", "price", "سعر",
        "afford", "down payment", "مقدم", "installment", "قسط", "deposit"
    ],
    "visit": [
        "visit", "زيارة", "see", "اشوف", "appointment", "موعد", "come", "اجي",
        "tour", "جولة", "show me", "ورني", "site visit", "meeting"
    ],
    "call": [
        "call me", "كلمني", "phone", "تليفون", "contact", "تواصل", "ring",
        "اتصل", "number", "رقم", "reach me"
    ],
    "bedrooms": [
        "1br", "2br", "3br", "4br", "1bed", "2bed", "3bed", "4bed",
        "bedroom", "غرفة", "غرف", "studio", "استوديو", "duplex", "دوبلكس",
        "penthouse", "بنتهاوس", "twin house", "townhouse"
    ],
    "preferences": [
        "garden", "جنينة", "view", "فيو", "floor", "دور", "finishing", "تشطيب",
        "compound", "كمبوند", "pool", "حمام سباحة", "parking", "جراج",
        "balcony", "بلكونة", "terrace", "روف", "corner", "كورنر",
        "prime", "front", "واجهة", "quiet", "هادي", "near", "قريب"
    ],
}

# =============================================================================
# Cache Settings
# =============================================================================
CACHE_DIR = "cache"
CACHE_EXPIRY_HOURS = 1  # Cache expires after 1 hour

# =============================================================================
# Output Settings
# =============================================================================
REPORTS_DIR = "reports"


