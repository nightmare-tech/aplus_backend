from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any
import json

from app import database, dependencies
from app.services.google_drive_service import GoogleDriveService
from app.models.user_model import User

router = APIRouter(
    prefix="/google-drive",
    tags=["Google Drive"]
)

def get_user_google_credentials(current_user: User) -> Dict[str, Any]:
    """
    Get user's Google credentials
    """
    if not current_user.google_credentials:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google Drive not connected. Please connect your Google account first."
        )
    
    try:
        return json.loads(current_user.google_credentials)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Google credentials. Please reconnect your Google account."
        )

@router.post("/upload")
async def upload_file_to_google_drive(
    file: UploadFile = File(...),
    folder_name: Optional[str] = None,
    current_user: User = Depends(dependencies.get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    Upload a file to user's Google Drive
    """
    try:
        # Get user's Google credentials
        credentials_data = get_user_google_credentials(current_user)
        
        # Initialize Google Drive service
        google_service = GoogleDriveService()
        credentials = google_service.get_credentials_from_token(credentials_data)
        
        # Read file content
        file_content = await file.read()
        
        # Create folder if specified
        folder_id = None
        if folder_name:
            folder_info = google_service.create_folder(folder_name, credentials)
            folder_id = folder_info['id']
        
        # Upload file to Google Drive
        file_info = google_service.upload_file_to_drive(
            file_content=file_content,
            filename=file.filename,
            mime_type=file.content_type,
            credentials=credentials,
            folder_id=folder_id
        )
        
        return {
            "message": "File uploaded to Google Drive successfully",
            "file": file_info,
            "folder_id": folder_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload file to Google Drive: {str(e)}"
        )

@router.get("/files")
def list_user_files(
    page_size: int = 10,
    current_user: User = Depends(dependencies.get_current_user)
):
    """
    List user's files from Google Drive
    """
    try:
        # Get user's Google credentials
        credentials_data = get_user_google_credentials(current_user)
        
        # Initialize Google Drive service
        google_service = GoogleDriveService()
        credentials = google_service.get_credentials_from_token(credentials_data)
        
        # List files
        files_info = google_service.list_user_files(credentials, page_size)
        
        return files_info
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list files from Google Drive: {str(e)}"
        )

@router.get("/files/{file_id}")
def get_file_info(
    file_id: str,
    current_user: User = Depends(dependencies.get_current_user)
):
    """
    Get information about a specific file from Google Drive
    """
    try:
        # Get user's Google credentials
        credentials_data = get_user_google_credentials(current_user)
        
        # Initialize Google Drive service
        google_service = GoogleDriveService()
        credentials = google_service.get_credentials_from_token(credentials_data)
        
        # Get file info
        file_info = google_service.get_file_from_drive(file_id, credentials)
        
        return file_info
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get file info from Google Drive: {str(e)}"
        )

@router.post("/folders")
def create_folder(
    folder_name: str,
    parent_folder_id: Optional[str] = None,
    current_user: User = Depends(dependencies.get_current_user)
):
    """
    Create a folder in user's Google Drive
    """
    try:
        # Get user's Google credentials
        credentials_data = get_user_google_credentials(current_user)
        
        # Initialize Google Drive service
        google_service = GoogleDriveService()
        credentials = google_service.get_credentials_from_token(credentials_data)
        
        # Create folder
        folder_info = google_service.create_folder(folder_name, credentials, parent_folder_id)
        
        return {
            "message": "Folder created in Google Drive successfully",
            "folder": folder_info
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create folder in Google Drive: {str(e)}"
        )

@router.delete("/files/{file_id}")
def delete_file(
    file_id: str,
    current_user: User = Depends(dependencies.get_current_user)
):
    """
    Delete a file from user's Google Drive
    """
    try:
        # Get user's Google credentials
        credentials_data = get_user_google_credentials(current_user)
        
        # Initialize Google Drive service
        google_service = GoogleDriveService()
        credentials = google_service.get_credentials_from_token(credentials_data)
        
        # Delete file
        success = google_service.delete_file_from_drive(file_id, credentials)
        
        if success:
            return {"message": "File deleted from Google Drive successfully"}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete file from Google Drive"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete file from Google Drive: {str(e)}"
        )
