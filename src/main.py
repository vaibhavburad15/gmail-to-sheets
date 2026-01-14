"""
Main Application Module
Orchestrates the Gmail to Google Sheets automation
"""

import os
import sys
import logging
import json
from datetime import datetime
from typing import Dict, List

from gmail_service import GmailService
from sheets_service import SheetsService
from email_parser import EmailParser
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('gmail_to_sheets.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


class StateManager:
    """
    Manages application state to prevent reprocessing emails
    
    State Storage Strategy:
    - Uses a JSON file to store processed email IDs
    - Persists between runs to ensure idempotency
    - Chosen for simplicity and human-readability
    - Alternative approaches: SQLite database, cloud storage
    """
    
    def __init__(self, state_file: str = 'state.json'):
        self.state_file = state_file
        self.processed_ids = set()
        self._load_state()
    
    def _load_state(self):
        """Load processed email IDs from state file"""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    data = json.load(f)
                    self.processed_ids = set(data.get('processed_ids', []))
                    logger.info(f"Loaded {len(self.processed_ids)} processed email IDs from state")
            except Exception as e:
                logger.error(f"Error loading state: {e}")
                self.processed_ids = set()
        else:
            logger.info("No existing state file found, starting fresh")
    
    def _save_state(self):
        """Save processed email IDs to state file"""
        try:
            data = {
                'processed_ids': list(self.processed_ids),
                'last_updated': datetime.now().isoformat()
            }
            with open(self.state_file, 'w') as f:
                json.dump(data, f, indent=2)
            logger.info(f"Saved state with {len(self.processed_ids)} processed IDs")
        except Exception as e:
            logger.error(f"Error saving state: {e}")
    
    def is_processed(self, email_id: str) -> bool:
        """Check if email has been processed"""
        return email_id in self.processed_ids
    
    def mark_processed(self, email_id: str):
        """Mark email as processed"""
        self.processed_ids.add(email_id)
    
    def mark_batch_processed(self, email_ids: List[str]):
        """Mark multiple emails as processed"""
        self.processed_ids.update(email_ids)
        self._save_state()
    
    def get_unprocessed_emails(self, emails: List[Dict]) -> List[Dict]:
        """Filter out already processed emails"""
        unprocessed = [
            email for email in emails
            if not self.is_processed(email['id'])
        ]
        logger.info(f"Found {len(unprocessed)} unprocessed emails out of {len(emails)} total")
        return unprocessed


class GmailToSheetsApp:
    """Main application class"""
    
    def __init__(self):
        """Initialize the application"""
        self.config = Config()
        self.state_manager = StateManager()
        self.gmail_service = None
        self.sheets_service = None
        
        logger.info("="*60)
        logger.info("Gmail to Google Sheets Automation")
        logger.info("="*60)
    
    def initialize_services(self):
        """Initialize Gmail and Sheets services"""
        try:
            logger.info("Initializing Gmail service...")
            self.gmail_service = GmailService(
                credentials_path=self.config.CREDENTIALS_PATH
            )
            
            logger.info("Initializing Google Sheets service...")
            self.sheets_service = SheetsService(
                spreadsheet_id=self.config.SPREADSHEET_ID,
                credentials_path=self.config.CREDENTIALS_PATH
            )
            
            # Initialize sheet with headers
            self.sheets_service.initialize_sheet()
            
            logger.info("Services initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing services: {e}")
            return False
    
    def process_emails(self) -> Dict:
        """
        Main email processing workflow
        
        Returns:
            Dictionary with processing statistics
        """
        stats = {
            'fetched': 0,
            'new': 0,
            'added_to_sheet': 0,
            'marked_as_read': 0,
            'errors': 0
        }
        
        try:
            # Step 1: Fetch unread emails
            logger.info("Fetching unread emails from Gmail...")
            emails = self.gmail_service.get_unread_emails(
                max_results=self.config.MAX_EMAILS
            )
            stats['fetched'] = len(emails)
            
            if not emails:
                logger.info("No unread emails found")
                return stats
            
            # Step 2: Parse and clean emails
            logger.info("Parsing email content...")
            parsed_emails = [EmailParser.parse_email(email) for email in emails]
            
            # Optional: Filter by subject if configured
            if self.config.SUBJECT_FILTER:
                logger.info(f"Applying subject filter: {self.config.SUBJECT_FILTER}")
                parsed_emails = EmailParser.filter_by_subject(
                    parsed_emails,
                    self.config.SUBJECT_FILTER
                )
            
            # Step 3: Filter out already processed emails
            new_emails = self.state_manager.get_unprocessed_emails(parsed_emails)
            stats['new'] = len(new_emails)
            
            if not new_emails:
                logger.info("All emails have been processed previously")
                return stats
            
            # Step 4: Append to Google Sheets
            logger.info(f"Adding {len(new_emails)} new emails to Google Sheets...")
            rows_added = self.sheets_service.append_emails(new_emails)
            stats['added_to_sheet'] = rows_added
            
            # Step 5: Mark emails as read
            if self.config.MARK_AS_READ:
                logger.info("Marking processed emails as read...")
                email_ids = [email['id'] for email in new_emails]
                marked_count = self.gmail_service.mark_multiple_as_read(email_ids)
                stats['marked_as_read'] = marked_count
            
            # Step 6: Update state
            email_ids = [email['id'] for email in new_emails]
            self.state_manager.mark_batch_processed(email_ids)
            
            logger.info("Processing completed successfully")
            
        except Exception as e:
            logger.error(f"Error during processing: {e}")
            stats['errors'] += 1
        
        return stats
    
    def run(self):
        """Main execution method"""
        try:
            # Initialize services
            if not self.initialize_services():
                logger.error("Failed to initialize services. Exiting.")
                return False
            
            # Process emails
            stats = self.process_emails()
            
            # Print summary
            logger.info("="*60)
            logger.info("PROCESSING SUMMARY")
            logger.info("="*60)
            logger.info(f"Emails fetched: {stats['fetched']}")
            logger.info(f"New emails: {stats['new']}")
            logger.info(f"Added to sheet: {stats['added_to_sheet']}")
            logger.info(f"Marked as read: {stats['marked_as_read']}")
            logger.info(f"Errors: {stats['errors']}")
            logger.info("="*60)
            
            if stats['added_to_sheet'] > 0:
                sheet_url = self.sheets_service.get_sheet_url()
                logger.info(f"View your sheet: {sheet_url}")
            
            return True
            
        except KeyboardInterrupt:
            logger.info("\nProcess interrupted by user")
            return False
        except Exception as e:
            logger.error(f"Fatal error: {e}")
            return False


def main():
    """Entry point"""
    app = GmailToSheetsApp()
    success = app.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
