import os
import io
from typing import Optional, Dict, Any
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
from fastapi import HTTPException, status
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class GoogleDriveService:
    """
    Service for handling Google Drive operations
    """
    
    # OAuth 2.0 scopes for Google Drive
    SCOPES = [
        'openid',  # OpenID Connect
        'https://www.googleapis.com/auth/userinfo.email',  # Access user email
        'https://www.googleapis.com/auth/userinfo.profile',  # Access user profile
        'https://www.googleapis.com/auth/drive.file',  # Create and manage files
        'https://www.googleapis.com/auth/drive.readonly'  # Read files
    ]
    
    def __init__(self):
        self.client_id = os.getenv('GOOGLE_CLIENT_ID')
        self.client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
        self.redirect_uri = os.getenv('GOOGLE_REDIRECT_URI', 'http://localhost:3000/auth/google/callback')
        
        if not self.client_id or not self.client_secret:
            raise ValueError("Google OAuth credentials not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET environment variables.")
    
    def get_authorization_url(self) -> str:
        """
        Get the Google OAuth authorization URL
        """
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.redirect_uri]
                }
            },
            scopes=self.SCOPES
        )
        flow.redirect_uri = self.redirect_uri
        
        authorization_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'
        )
        
        return authorization_url
    
    def exchange_code_for_token(self, code: str) -> Dict[str, Any]:
        """
        Exchange authorization code for access token
        """
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.redirect_uri]
                }
            },
            scopes=self.SCOPES
        )
        flow.redirect_uri = self.redirect_uri
        
        try:
            print(f"Google OAuth Debug - Client ID: {self.client_id[:20]}...")
            print(f"Google OAuth Debug - Redirect URI: {self.redirect_uri}")
            print(f"Google OAuth Debug - Code: {code[:20]}...")
            print(f"Google OAuth Debug - Scopes: {self.SCOPES}")
            
            flow.fetch_token(code=code)
            credentials = flow.credentials
            
            return {
                'token': credentials.token,
                'refresh_token': credentials.refresh_token,
                'token_uri': credentials.token_uri,
                'client_id': credentials.client_id,
                'client_secret': credentials.client_secret,
                'scopes': credentials.scopes
            }
        except Exception as e:
            print(f"Google OAuth Error: {str(e)}")
            print(f"Google OAuth Error Type: {type(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to exchange code for token: {str(e)}"
            )
    
    def get_credentials_from_token(self, token_data: Dict[str, Any]) -> Credentials:
        """
        Create Credentials object from stored token data
        """
        return Credentials(
            token=token_data['token'],
            refresh_token=token_data.get('refresh_token'),
            token_uri=token_data['token_uri'],
            client_id=token_data['client_id'],
            client_secret=token_data['client_secret'],
            scopes=token_data['scopes']
        )
    
    def refresh_credentials(self, credentials: Credentials) -> Credentials:
        """
        Refresh expired credentials
        """
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        return credentials
    
    def get_drive_service(self, credentials: Credentials):
        """
        Get Google Drive service instance
        """
        credentials = self.refresh_credentials(credentials)
        return build('drive', 'v3', credentials=credentials)
    
    def upload_file_to_drive(
        self, 
        file_content: bytes, 
        filename: str, 
        mime_type: str,
        credentials: Credentials,
        folder_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Upload a file to user's Google Drive
        """
        try:
            drive_service = self.get_drive_service(credentials)
            
            # Create file metadata
            file_metadata = {
                'name': filename,
                'parents': [folder_id] if folder_id else []
            }
            
            # Create media upload
            media = MediaIoBaseUpload(
                io.BytesIO(file_content),
                mimetype=mime_type,
                resumable=True
            )
            
            # Upload file
            file = drive_service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id,name,webViewLink,size,mimeType,createdTime'
            ).execute()
            
            return {
                'id': file.get('id'),
                'name': file.get('name'),
                'webViewLink': file.get('webViewLink'),
                'size': int(file.get('size', 0)),
                'mimeType': file.get('mimeType'),
                'createdTime': file.get('createdTime')
            }
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload file to Google Drive: {str(e)}"
            )
    
    def get_file_from_drive(self, file_id: str, credentials: Credentials) -> Dict[str, Any]:
        """
        Get file information from Google Drive
        """
        try:
            drive_service = self.get_drive_service(credentials)
            
            file = drive_service.files().get(
                fileId=file_id,
                fields='id,name,webViewLink,size,mimeType,createdTime,modifiedTime'
            ).execute()
            
            return {
                'id': file.get('id'),
                'name': file.get('name'),
                'webViewLink': file.get('webViewLink'),
                'size': int(file.get('size', 0)),
                'mimeType': file.get('mimeType'),
                'createdTime': file.get('createdTime'),
                'modifiedTime': file.get('modifiedTime')
            }
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File not found in Google Drive: {str(e)}"
            )
    
    def list_user_files(self, credentials: Credentials, page_size: int = 10) -> Dict[str, Any]:
        """
        List user's files from Google Drive
        """
        try:
            drive_service = self.get_drive_service(credentials)
            
            results = drive_service.files().list(
                pageSize=page_size,
                fields="nextPageToken, files(id, name, webViewLink, size, mimeType, createdTime)"
            ).execute()
            
            files = results.get('files', [])
            
            return {
                'files': files,
                'nextPageToken': results.get('nextPageToken')
            }
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to list files from Google Drive: {str(e)}"
            )
    
    def create_folder(self, folder_name: str, credentials: Credentials, parent_folder_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Create a folder in user's Google Drive
        """
        try:
            drive_service = self.get_drive_service(credentials)
            
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'parents': [parent_folder_id] if parent_folder_id else []
            }
            
            folder = drive_service.files().create(
                body=file_metadata,
                fields='id,name,webViewLink'
            ).execute()
            
            return {
                'id': folder.get('id'),
                'name': folder.get('name'),
                'webViewLink': folder.get('webViewLink')
            }
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create folder in Google Drive: {str(e)}"
            )
    
    def delete_file_from_drive(self, file_id: str, credentials: Credentials) -> bool:
        """
        Delete a file from user's Google Drive
        """
        try:
            drive_service = self.get_drive_service(credentials)
            drive_service.files().delete(fileId=file_id).execute()
            return True
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete file from Google Drive: {str(e)}"
            )
