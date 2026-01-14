"""
Google Sheets Service Module
Handles authentication and data writing to Google Sheets API
"""

import os
import pickle
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from typing import List, Dict, Optional
import logging

# Google Sheets API scopes
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

logger = logging.getLogger(__name__)


class SheetsService:
    """Service class for Google Sheets API operations"""
    
    def __init__(self, spreadsheet_id: str, 
                 credentials_path: str = 'credentials/credentials.json'):
        """
        Initialize Sheets service with OAuth2 authentication
        
        Args:
            spreadsheet_id: Google Sheets spreadsheet ID
            credentials_path: Path to OAuth2 credentials JSON file
        """
        self.credentials_path = credentials_path
        self.token_path = 'credentials/sheets_token.pickle'
        self.spreadsheet_id = spreadsheet_id
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        """
        Authenticate using OAuth2 flow
        Uses sheets_token.pickle for cached credentials
        """
        creds = None
        
        # Load cached credentials if they exist
        if os.path.exists(self.token_path):
            with open(self.token_path, 'rb') as token:
                creds = pickle.load(token)
        
        # If no valid credentials, authenticate
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("Refreshing expired Sheets credentials...")
                creds.refresh(Request())
            else:
                logger.info("Starting OAuth2 authentication flow for Sheets...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Save credentials for next run
            with open(self.token_path, 'wb') as token:
                pickle.dump(creds, token)
        
        # Build Sheets service
        self.service = build('sheets', 'v4', credentials=creds)
        logger.info("Sheets service authenticated successfully")
    
    def initialize_sheet(self, sheet_name: str = 'Sheet1'):
        """
        Initialize sheet with headers if not already present
        
        Args:
            sheet_name: Name of the sheet tab
        """
        try:
            # Check if headers exist
            result = self.service.spreadsheets().values().get(
                spreadsheetId=self.spreadsheet_id,
                range=f'{sheet_name}!A1:D1'
            ).execute()
            
            values = result.get('values', [])
            
            if not values or values[0] != ['From', 'Subject', 'Date', 'Content']:
                # Add headers
                headers = [['From', 'Subject', 'Date', 'Content']]
                self.service.spreadsheets().values().update(
                    spreadsheetId=self.spreadsheet_id,
                    range=f'{sheet_name}!A1:D1',
                    valueInputOption='RAW',
                    body={'values': headers}
                ).execute()
                logger.info("Sheet headers initialized")
            else:
                logger.info("Sheet headers already exist")
                
        except HttpError as error:
            logger.error(f"Error initializing sheet: {error}")
    
    def get_existing_email_ids(self, sheet_name: str = 'Sheet1') -> set:
        """
        Get set of existing email IDs to prevent duplicates
        Note: This requires storing email ID in a hidden column or using content hash
        
        Args:
            sheet_name: Name of the sheet tab
            
        Returns:
            Set of existing email identifiers
        """
        try:
            # Get all data from the sheet
            result = self.service.spreadsheets().values().get(
                spreadsheetId=self.spreadsheet_id,
                range=f'{sheet_name}!A:D'
            ).execute()
            
            values = result.get('values', [])
            
            if len(values) <= 1:  # Only headers or empty
                return set()
            
            # Create unique identifiers from sender + subject + date
            existing_ids = set()
            for row in values[1:]:  # Skip header
                if len(row) >= 3:
                    # Use combination of from, subject, and date as unique ID
                    unique_id = f"{row[0]}|{row[1]}|{row[2]}"
                    existing_ids.add(unique_id)
            
            logger.info(f"Found {len(existing_ids)} existing emails in sheet")
            return existing_ids
            
        except HttpError as error:
            logger.error(f"Error reading existing emails: {error}")
            return set()
    
    def append_emails(self, emails: List[Dict], sheet_name: str = 'Sheet1') -> int:
        """
        Append new emails to the sheet
        
        Args:
            emails: List of email dictionaries
            sheet_name: Name of the sheet tab
            
        Returns:
            Number of emails successfully added
        """
        if not emails:
            logger.info("No emails to append")
            return 0
        
        try:
            # Get existing emails to prevent duplicates
            existing_ids = self.get_existing_email_ids(sheet_name)
            
            # Filter out duplicates
            new_emails = []
            for email in emails:
                unique_id = f"{email['from']}|{email['subject']}|{email['date']}"
                if unique_id not in existing_ids:
                    new_emails.append(email)
            
            if not new_emails:
                logger.info("All emails already exist in sheet (duplicates prevented)")
                return 0
            
            # Prepare rows for insertion
            rows = []
            for email in new_emails:
                # Clean content - remove HTML tags if present
                content = email['content']
                if len(content) > 1000:  # Limit content length
                    content = content[:1000] + "... (truncated)"
                
                rows.append([
                    email['from'],
                    email['subject'],
                    email['date'],
                    content
                ])
            
            # Append to sheet
            body = {'values': rows}
            result = self.service.spreadsheets().values().append(
                spreadsheetId=self.spreadsheet_id,
                range=f'{sheet_name}!A:D',
                valueInputOption='RAW',
                insertDataOption='INSERT_ROWS',
                body=body
            ).execute()
            
            updates = result.get('updates', {})
            rows_added = updates.get('updatedRows', 0)
            
            logger.info(f"Successfully added {rows_added} new emails to sheet")
            return rows_added
            
        except HttpError as error:
            logger.error(f"Error appending to sheet: {error}")
            return 0
    
    def get_sheet_url(self) -> str:
        """Get the URL to view the spreadsheet"""
        return f"https://docs.google.com/spreadsheets/d/{self.spreadsheet_id}"
