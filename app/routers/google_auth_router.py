from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from typing import Dict, Any
import json
from pydantic import BaseModel

from app import database, dependencies
from app.services.google_drive_service import GoogleDriveService
from app.models.user_model import User

class GoogleCallbackRequest(BaseModel):
    code: str
    state: str = None

router = APIRouter(
    prefix="/auth/google",
    tags=["Google Authentication"]
)

@router.get("/authorize")
def authorize_google():
    """
    Initiate Google OAuth flow
    """
    try:
        google_service = GoogleDriveService()
        auth_url = google_service.get_authorization_url()
        return {"authorization_url": auth_url}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initiate Google OAuth: {str(e)}"
        )

@router.get("/callback")
def google_callback_get(
    code: str = None,
    error: str = None,
    state: str = None
):
    """
    Handle Google OAuth callback (GET request from Google)
    Redirect to frontend with the authorization code
    """
    if error:
        # Redirect to frontend with error
        return RedirectResponse(
            url=f"http://localhost:3000/auth/google/callback?error={error}",
            status_code=302
        )
    
    if not code:
        # Redirect to frontend with error
        return RedirectResponse(
            url="http://localhost:3000/auth/google/callback?error=no_code",
            status_code=302
        )
    
    # Redirect to frontend with the code
    return RedirectResponse(
        url=f"http://localhost:3000/auth/google/callback?code={code}&state={state or ''}",
        status_code=302
    )

@router.post("/callback")
def google_callback(
    request_data: GoogleCallbackRequest,
    current_user: User = Depends(dependencies.get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    Handle Google OAuth callback and store credentials
    """
    try:
        code = request_data.code
        
        google_service = GoogleDriveService()
        token_data = google_service.exchange_code_for_token(code)
        
        # Store Google credentials in user's profile
        # In a real app, you'd store this securely in the database
        current_user.google_credentials = json.dumps(token_data)
        db.commit()
        
        return {
            "message": "Google Drive connected successfully",
            "user_id": current_user.id,
            "has_google_access": True
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to connect Google Drive: {str(e)}"
        )

@router.get("/status")
def get_google_status(
    current_user: User = Depends(dependencies.get_current_user)
):
    """
    Check if user has Google Drive connected
    """
    has_google_access = bool(current_user.google_credentials)
    
    return {
        "user_id": current_user.id,
        "has_google_access": has_google_access,
        "google_connected": has_google_access
    }

@router.delete("/disconnect")
def disconnect_google(
    current_user: User = Depends(dependencies.get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    Disconnect Google Drive
    """
    current_user.google_credentials = None
    db.commit()
    
    return {
        "message": "Google Drive disconnected successfully",
        "user_id": current_user.id,
        "has_google_access": False
    }
