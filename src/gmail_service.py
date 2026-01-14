"""
Gmail Service Module
Handles authentication and email retrieval from Gmail API
"""

import os
import pickle
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import base64
from email.mime.text import MIMEText
from typing import List, Dict, Optional
import logging

# Gmail API scopes
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly',
          'https://www.googleapis.com/auth/gmail.modify']

logger = logging.getLogger(__name__)


class GmailService:
    """Service class for Gmail API operations"""
    
    def __init__(self, credentials_path: str = 'credentials/credentials.json'):
        """
        Initialize Gmail service with OAuth2 authentication
        
        Args:
            credentials_path: Path to OAuth2 credentials JSON file
        """
        self.credentials_path = credentials_path
        self.token_path = 'credentials/token.pickle'
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        """
        Authenticate using OAuth2 flow
        Uses token.pickle for cached credentials to avoid repeated auth
        """
        creds = None
        
        # Load cached credentials if they exist
        if os.path.exists(self.token_path):
            with open(self.token_path, 'rb') as token:
                creds = pickle.load(token)
        
        # If no valid credentials, authenticate
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("Refreshing expired credentials...")
                creds.refresh(Request())
            else:
                logger.info("Starting OAuth2 authentication flow...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Save credentials for next run
            with open(self.token_path, 'wb') as token:
                pickle.dump(creds, token)
        
        # Build Gmail service
        self.service = build('gmail', 'v1', credentials=creds)
        logger.info("Gmail service authenticated successfully")
    
    def get_unread_emails(self, max_results: int = 100) -> List[Dict]:
        """
        Fetch unread emails from inbox
        
        Args:
            max_results: Maximum number of emails to retrieve
            
        Returns:
            List of email dictionaries with parsed data
        """
        try:
            # Query for unread emails in inbox
            results = self.service.users().messages().list(
                userId='me',
                q='is:unread in:inbox',
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            
            if not messages:
                logger.info("No unread emails found")
                return []
            
            logger.info(f"Found {len(messages)} unread emails")
            
            # Fetch full details for each message
            emails = []
            for message in messages:
                email_data = self._get_email_details(message['id'])
                if email_data:
                    emails.append(email_data)
            
            return emails
            
        except HttpError as error:
            logger.error(f"An error occurred: {error}")
            return []
    
    def _get_email_details(self, message_id: str) -> Optional[Dict]:
        """
        Get detailed information for a specific email
        
        Args:
            message_id: Gmail message ID
            
        Returns:
            Dictionary containing email details
        """
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()
            
            # Extract headers
            headers = message['payload']['headers']
            subject = self._get_header(headers, 'Subject')
            sender = self._get_header(headers, 'From')
            date = self._get_header(headers, 'Date')
            
            # Extract email body
            body = self._get_email_body(message['payload'])
            
            return {
                'id': message_id,
                'from': sender,
                'subject': subject,
                'date': date,
                'content': body,
                'snippet': message.get('snippet', '')
            }
            
        except HttpError as error:
            logger.error(f"Error fetching email {message_id}: {error}")
            return None
    
    def _get_header(self, headers: List[Dict], name: str) -> str:
        """Extract specific header value from email headers"""
        for header in headers:
            if header['name'].lower() == name.lower():
                return header['value']
        return ''
    
    def _get_email_body(self, payload: Dict) -> str:
        """
        Extract email body from payload
        Handles both plain text and multipart messages
        """
        body = ''
        
        if 'parts' in payload:
            # Multipart message
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        body = base64.urlsafe_b64decode(
                            part['body']['data']
                        ).decode('utf-8')
                        break
                elif part['mimeType'] == 'text/html' and not body:
                    # Fallback to HTML if plain text not available
                    if 'data' in part['body']:
                        body = base64.urlsafe_b64decode(
                            part['body']['data']
                        ).decode('utf-8')
        else:
            # Single part message
            if 'data' in payload['body']:
                body = base64.urlsafe_b64decode(
                    payload['body']['data']
                ).decode('utf-8')
        
        return body
    
    def mark_as_read(self, message_id: str) -> bool:
        """
        Mark an email as read
        
        Args:
            message_id: Gmail message ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            logger.debug(f"Marked email {message_id} as read")
            return True
        except HttpError as error:
            logger.error(f"Error marking email as read: {error}")
            return False
    
    def mark_multiple_as_read(self, message_ids: List[str]) -> int:
        """
        Mark multiple emails as read
        
        Args:
            message_ids: List of Gmail message IDs
            
        Returns:
            Number of emails successfully marked as read
        """
        success_count = 0
        for message_id in message_ids:
            if self.mark_as_read(message_id):
                success_count += 1
        return success_count
