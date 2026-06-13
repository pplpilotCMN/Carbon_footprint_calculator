"""
Models package for Carbon Footprint Calculator
Contains all database models for the application
"""

from .user import User, db
from .activity import Activity, ActivityType
from .transport import Transport
from .daily_log import DailyLog
from .carbon_intensity import CarbonIntensityCache

# Export all models
__all__ = [
    'User',
    'Activity',
    'ActivityType',
    'Transport',
    'DailyLog',
    'CarbonIntensityCache',
    'db'
]
