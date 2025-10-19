"""
Google Calendar API Authentication Helper

Handles OAuth 2.0 authentication flow and credential management.
"""

import os
import sys
from pathlib import Path
from typing import Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# OAuth 2.0 scope for full calendar access
SCOPES = ['https://www.googleapis.com/auth/calendar']

# Default paths for credentials
CONFIG_DIR = Path(__file__).parent.parent / 'config'
CREDENTIALS_FILE = CONFIG_DIR / 'credentials.json'
TOKEN_FILE = CONFIG_DIR / 'token.json'


class AuthenticationError(Exception):
    """Custom exception for authentication errors"""
    pass


def get_credentials() -> Credentials:
    """
    Obtains valid user credentials from storage or initiates OAuth flow.
    
    Returns:
        Credentials: Valid Google OAuth2 credentials
        
    Raises:
        AuthenticationError: If authentication fails or credentials.json is missing
    """
    creds = None
    
    # Load existing token if available
    if TOKEN_FILE.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        except Exception as e:
            print(f"⚠️  Warning: Could not load existing token: {e}")
            creds = None
    
    # Refresh or obtain new credentials
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                print(f"⚠️  Token refresh failed: {e}")
                # Remove invalid token and re-authenticate
                if TOKEN_FILE.exists():
                    TOKEN_FILE.unlink()
                creds = None
        
        if not creds:
            # Initiate new OAuth flow
            if not CREDENTIALS_FILE.exists():
                raise AuthenticationError(
                    f"\n❌ credentials.json not found!\n\n"
                    f"Please follow these steps:\n"
                    f"1. Go to https://console.cloud.google.com/\n"
                    f"2. Enable the Google Calendar API\n"
                    f"3. Create OAuth 2.0 credentials (Desktop app)\n"
                    f"4. Download credentials.json\n"
                    f"5. Place it at: {CREDENTIALS_FILE}\n"
                )
            
            try:
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(CREDENTIALS_FILE), 
                    SCOPES
                )
                creds = flow.run_local_server(port=0)
            except Exception as e:
                raise AuthenticationError(f"OAuth flow failed: {e}")
        
        # Save credentials for next run
        try:
            TOKEN_FILE.write_text(creds.to_json())
        except Exception as e:
            print(f"⚠️  Warning: Could not save token: {e}")
    
    return creds


def get_calendar_service():
    """
    Creates and returns an authenticated Google Calendar API service.
    
    Returns:
        Resource: Google Calendar API service instance
        
    Raises:
        AuthenticationError: If authentication fails
    """
    try:
        creds = get_credentials()
        service = build('calendar', 'v3', credentials=creds)
        return service
    except HttpError as error:
        raise AuthenticationError(f"Failed to build Calendar service: {error}")


def verify_authentication() -> bool:
    """
    Verifies that authentication is working by making a test API call.
    
    Returns:
        bool: True if authentication successful, False otherwise
    """
    try:
        service = get_calendar_service()
        # Simple test call to verify authentication
        service.calendarList().list(maxResults=1).execute()
        return True
    except Exception as e:
        print(f"❌ Authentication verification failed: {e}")
        return False


def reset_authentication():
    """
    Removes stored credentials, forcing re-authentication on next use.
    """
    if TOKEN_FILE.exists():
        TOKEN_FILE.unlink()
        print("✅ Token removed. You'll need to re-authenticate on next use.")
    else:
        print("ℹ️  No token file found.")
