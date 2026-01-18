"""
Database package for Adam Conversation Analyzer
Handles SQLite database connections and data persistence
"""

from .db_manager import DatabaseManager
from .repositories import (
    ConversationRepository,
    EvaluationRepository,
    ConversionEventRepository,
    LeadAnalysisRepository,
    ProcessingMetadataRepository
)
from .run_stats_repository import RunStatisticsRepository

__all__ = [
    'DatabaseManager',
    'ConversationRepository',
    'EvaluationRepository',
    'ConversionEventRepository',
    'LeadAnalysisRepository',
    'ProcessingMetadataRepository',
    'RunStatisticsRepository'
]

