"""
Email Parser Module
Contains utilities for parsing and cleaning email content
"""

import re
from html.parser import HTMLParser
from typing import Dict
import logging

logger = logging.getLogger(__name__)


class HTMLStripper(HTMLParser):
    """Simple HTML tag stripper"""
    
    def __init__(self):
        super().__init__()
        self.reset()
        self.strict = False
        self.convert_charrefs = True
        self.text = []
    
    def handle_data(self, data):
        self.text.append(data)
    
    def get_data(self):
        return ''.join(self.text)


class EmailParser:
    """Utility class for parsing and cleaning email data"""
    
    @staticmethod
    def strip_html(html_content: str) -> str:
        """
        Strip HTML tags from content and return plain text
        
        Args:
            html_content: HTML string
            
        Returns:
            Plain text string
        """
        try:
            stripper = HTMLStripper()
            stripper.feed(html_content)
            text = stripper.get_data()
            
            # Clean up extra whitespace
            text = re.sub(r'\s+', ' ', text)
            text = text.strip()
            
            return text
        except Exception as e:
            logger.error(f"Error stripping HTML: {e}")
            return html_content
    
    @staticmethod
    def clean_email_content(content: str) -> str:
        """
        Clean email content by removing HTML, excessive whitespace, etc.
        
        Args:
            content: Raw email content
            
        Returns:
            Cleaned plain text
        """
        # Check if content contains HTML tags
        if '<html' in content.lower() or '<body' in content.lower() or '<div' in content.lower():
            content = EmailParser.strip_html(content)
        
        # Remove excessive newlines
        content = re.sub(r'\n\s*\n', '\n\n', content)
        
        # Remove leading/trailing whitespace
        content = content.strip()
        
        return content
    
    @staticmethod
    def extract_sender_email(from_field: str) -> str:
        """
        Extract email address from 'From' field
        Example: "John Doe <john@example.com>" -> "john@example.com"
        
        Args:
            from_field: Raw 'From' header value
            
        Returns:
            Email address
        """
        # Try to extract email from angle brackets
        match = re.search(r'<(.+?)>', from_field)
        if match:
            return match.group(1)
        
        # If no brackets, check if it's just an email
        if '@' in from_field:
            return from_field.strip()
        
        return from_field
    
    @staticmethod
    def parse_email(raw_email: Dict) -> Dict:
        """
        Parse and clean raw email data
        
        Args:
            raw_email: Raw email dictionary from Gmail API
            
        Returns:
            Cleaned email dictionary
        """
        return {
            'id': raw_email.get('id', ''),
            'from': raw_email.get('from', ''),
            'subject': raw_email.get('subject', '(No Subject)'),
            'date': raw_email.get('date', ''),
            'content': EmailParser.clean_email_content(
                raw_email.get('content', '')
            )
        }
    
    @staticmethod
    def validate_email(email: Dict) -> bool:
        """
        Validate that email has required fields
        
        Args:
            email: Email dictionary
            
        Returns:
            True if valid, False otherwise
        """
        required_fields = ['from', 'subject', 'date', 'content']
        
        for field in required_fields:
            if field not in email or not email[field]:
                logger.warning(f"Email missing required field: {field}")
                return False
        
        return True
    
    @staticmethod
    def filter_by_subject(emails: list, keyword: str) -> list:
        """
        Filter emails by subject keyword (bonus feature)
        
        Args:
            emails: List of email dictionaries
            keyword: Keyword to search for in subject
            
        Returns:
            Filtered list of emails
        """
        filtered = [
            email for email in emails
            if keyword.lower() in email.get('subject', '').lower()
        ]
        
        logger.info(f"Filtered {len(filtered)} emails matching keyword: {keyword}")
        return filtered
