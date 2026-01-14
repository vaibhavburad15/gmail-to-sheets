"""
Configuration Module
Contains all configuration settings for the application
"""

import os
from typing import Optional


class Config:
    """Application configuration class"""
    
    # OAuth Credentials
    CREDENTIALS_PATH: str = os.getenv(
        'GMAIL_CREDENTIALS_PATH',
        'credentials/credentials.json'
    )
    
    # Google Sheets Configuration
    SPREADSHEET_ID: str = os.getenv(
        'SPREADSHEET_ID',
        ''  # User must provide this
    )
    
    # Email Processing Settings
    MAX_EMAILS: int = int(os.getenv('MAX_EMAILS', '100'))
    MARK_AS_READ: bool = os.getenv('MARK_AS_READ', 'true').lower() == 'true'
    
    # Optional: Subject filter (bonus feature)
    SUBJECT_FILTER: Optional[str] = os.getenv('SUBJECT_FILTER', None)
    
    # State Management
    STATE_FILE: str = os.getenv('STATE_FILE', 'state.json')
    
    def __init__(self):
        """Validate required configuration"""
        if not self.SPREADSHEET_ID:
            raise ValueError(
                "SPREADSHEET_ID is required. Set it as environment variable or in config.py"
            )
    
    def __repr__(self):
        return (
            f"Config(spreadsheet_id={self.SPREADSHEET_ID[:10]}..., "
            f"max_emails={self.MAX_EMAILS}, "
            f"mark_as_read={self.MARK_AS_READ})"
        )
