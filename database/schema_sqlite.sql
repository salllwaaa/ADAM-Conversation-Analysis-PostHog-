-- Adam Conversation Analyzer Database Schema
-- SQLite Version

-- ============================================================================
-- Table: conversations
-- Stores raw conversation messages from PostHog
-- ============================================================================
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone TEXT NOT NULL,
    user_message TEXT,
    adam_reply TEXT,
    wa_message_received TEXT,
    client_app TEXT,
    timestamp TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(phone, timestamp, user_message)
);

CREATE INDEX IF NOT EXISTS idx_conversations_phone ON conversations(phone);
CREATE INDEX IF NOT EXISTS idx_conversations_timestamp ON conversations(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_conversations_phone_timestamp ON conversations(phone, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_conversations_created_at ON conversations(created_at DESC);

-- ============================================================================
-- Table: evaluations
-- Stores quality evaluations from PostHog
-- ============================================================================
CREATE TABLE IF NOT EXISTS evaluations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone TEXT NOT NULL,
    helpfulness INTEGER,
    relevance INTEGER,
    accuracy INTEGER,
    timestamp TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(phone, timestamp)
);

CREATE INDEX IF NOT EXISTS idx_evaluations_phone ON evaluations(phone);
CREATE INDEX IF NOT EXISTS idx_evaluations_timestamp ON evaluations(timestamp DESC);

-- ============================================================================
-- Table: conversion_events
-- Stores conversion events (appointments, brochures, visits, handovers)
-- ============================================================================
CREATE TABLE IF NOT EXISTS conversion_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone TEXT NOT NULL,
    event_type TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(phone, event_type, timestamp)
);

CREATE INDEX IF NOT EXISTS idx_conversion_events_phone ON conversion_events(phone);
CREATE INDEX IF NOT EXISTS idx_conversion_events_type ON conversion_events(event_type);
CREATE INDEX IF NOT EXISTS idx_conversion_events_timestamp ON conversion_events(timestamp DESC);

-- ============================================================================
-- Table: lead_analysis
-- Stores extracted insights and lead scores
-- ============================================================================
CREATE TABLE IF NOT EXISTS lead_analysis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone TEXT NOT NULL UNIQUE,
    
    -- Extracted Insights (JSON stored as TEXT)
    insights TEXT,
    
    -- Lead Score Components
    score_engagement INTEGER DEFAULT 0,
    score_specificity INTEGER DEFAULT 0,
    score_budget INTEGER DEFAULT 0,
    score_location INTEGER DEFAULT 0,
    score_visit INTEGER DEFAULT 0,
    score_recency INTEGER DEFAULT 0,
    score_conversion INTEGER DEFAULT 0,
    score_total INTEGER DEFAULT 0,
    
    -- Lead Stage
    stage TEXT DEFAULT 'COLD',
    priority INTEGER DEFAULT 4,
    
    -- Metadata
    message_count INTEGER DEFAULT 0,
    first_message_at TEXT,
    last_message_at TEXT,
    
    -- Processing tracking
    processed_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_lead_analysis_phone ON lead_analysis(phone);
CREATE INDEX IF NOT EXISTS idx_lead_analysis_stage ON lead_analysis(stage);
CREATE INDEX IF NOT EXISTS idx_lead_analysis_score ON lead_analysis(score_total DESC);
CREATE INDEX IF NOT EXISTS idx_lead_analysis_updated ON lead_analysis(updated_at DESC);

-- ============================================================================
-- Table: processing_metadata
-- Tracks what's been processed to avoid reprocessing
-- ============================================================================
CREATE TABLE IF NOT EXISTS processing_metadata (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone TEXT NOT NULL UNIQUE,
    last_processed_timestamp TEXT NOT NULL,
    last_message_count INTEGER DEFAULT 0,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_processing_phone ON processing_metadata(phone);
CREATE INDEX IF NOT EXISTS idx_processing_timestamp ON processing_metadata(last_processed_timestamp DESC);

-- ============================================================================
-- Table: run_statistics
-- Tracks token consumption and performance metrics for each run
-- ============================================================================
CREATE TABLE IF NOT EXISTS run_statistics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_date TEXT DEFAULT CURRENT_TIMESTAMP,
    date_range_start TEXT NOT NULL,
    date_range_end TEXT NOT NULL,
    
    -- Processing stats
    total_leads INTEGER DEFAULT 0,
    new_leads_processed INTEGER DEFAULT 0,
    existing_leads_loaded INTEGER DEFAULT 0,
    
    -- Message stats
    total_messages_fetched INTEGER DEFAULT 0,
    new_messages_stored INTEGER DEFAULT 0,
    
    -- Token consumption (estimated)
    estimated_tokens_used INTEGER DEFAULT 0,
    
    -- Lead distribution
    hot_leads INTEGER DEFAULT 0,
    warm_leads INTEGER DEFAULT 0,
    nurture_leads INTEGER DEFAULT 0,
    cold_leads INTEGER DEFAULT 0,
    
    -- Timing
    execution_time_seconds REAL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_run_statistics_date ON run_statistics(run_date DESC);

