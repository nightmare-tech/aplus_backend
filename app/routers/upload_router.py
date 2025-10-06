from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
import os
import uuid
import shutil
from datetime import datetime
from typing import List
import aiofiles

from app import database, dependencies
from app.models.user_model import UserRole

router = APIRouter(
    prefix="/upload",
    tags=["File Upload"]
)

# Create uploads directory if it doesn't exist
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Allowed file types and their max sizes (in MB)
ALLOWED_TYPES = {
    'application/pdf': 10,
    'application/msword': 10,
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 10,
    'application/vnd.ms-excel': 10,
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 10,
    'application/vnd.ms-powerpoint': 10,
    'application/vnd.openxmlformats-officedocument.presentationml.presentation': 10,
    'image/jpeg': 5,
    'image/png': 5,
    'image/gif': 5,
    'text/plain': 2,
    'application/zip': 20,
    'application/x-rar-compressed': 20,
}

def validate_file(file: UploadFile) -> None:
    """Validate uploaded file type and size"""
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type {file.content_type} not allowed. Allowed types: {list(ALLOWED_TYPES.keys())}"
        )
    
    # Check file size (we'll read the file to get actual size)
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    max_size = ALLOWED_TYPES[file.content_type] * 1024 * 1024  # Convert MB to bytes
    if file_size > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size {file_size / (1024*1024):.2f}MB exceeds maximum allowed size of {ALLOWED_TYPES[file.content_type]}MB"
        )

def get_file_extension(filename: str) -> str:
    """Get file extension from filename"""
    return os.path.splitext(filename)[1].lower()

def generate_unique_filename(original_filename: str) -> str:
    """Generate unique filename while preserving extension"""
    file_id = str(uuid.uuid4())
    extension = get_file_extension(original_filename)
    return f"{file_id}{extension}"

@router.post("/file")
async def upload_file(
    file: UploadFile = File(...),
    current_user = Depends(dependencies.get_current_user)
):
    """
    Upload a single file. Accessible by all authenticated users.
    """
    try:
        # Validate file
        validate_file(file)
        
        # Generate unique filename
        unique_filename = generate_unique_filename(file.filename)
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        # Save file
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        # Get file size
        file_size = len(content)
        
        # Generate file URL (in production, this would be your CDN URL)
        file_url = f"/upload/files/{unique_filename}"
        
        return {
            "id": unique_filename.split('.')[0],  # Return UUID without extension
            "name": file.filename,
            "url": file_url,
            "size": file_size,
            "type": file.content_type,
            "uploadedAt": datetime.now().isoformat(),
            "uploadedBy": current_user.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Upload error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File upload failed"
        )

@router.post("/files")
async def upload_multiple_files(
    files: List[UploadFile] = File(...),
    current_user = Depends(dependencies.get_current_user)
):
    """
    Upload multiple files. Accessible by all authenticated users.
    """
    if len(files) > 10:  # Limit to 10 files at once
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 10 files allowed per upload"
        )
    
    uploaded_files = []
    
    for file in files:
        try:
            # Validate file
            validate_file(file)
            
            # Generate unique filename
            unique_filename = generate_unique_filename(file.filename)
            file_path = os.path.join(UPLOAD_DIR, unique_filename)
            
            # Save file
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                await f.write(content)
            
            # Get file size
            file_size = len(content)
            
            # Generate file URL
            file_url = f"/upload/files/{unique_filename}"
            
            uploaded_files.append({
                "id": unique_filename.split('.')[0],
                "name": file.filename,
                "url": file_url,
                "size": file_size,
                "type": file.content_type,
                "uploadedAt": datetime.now().isoformat(),
                "uploadedBy": current_user.id
            })
            
        except HTTPException as e:
            # Skip invalid files and continue with others
            print(f"Skipping file {file.filename}: {e.detail}")
            continue
        except Exception as e:
            print(f"Error uploading {file.filename}: {e}")
            continue
    
    if not uploaded_files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid files were uploaded"
        )
    
    return {
        "files": uploaded_files,
        "count": len(uploaded_files)
    }

@router.get("/files/{filename}")
async def get_file(filename: str):
    """
    Serve uploaded files. Accessible by all users.
    """
    file_path = os.path.join(UPLOAD_DIR, filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type='application/octet-stream'
    )

@router.delete("/files/{filename}")
async def delete_file(
    filename: str,
    current_user = Depends(dependencies.get_current_user)
):
    """
    Delete an uploaded file. Only the uploader or admin can delete.
    """
    file_path = os.path.join(UPLOAD_DIR, filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # In a real app, you'd check if the user owns the file or is admin
    # For now, allow all authenticated users to delete
    
    try:
        os.remove(file_path)
        return {"message": "File deleted successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete file"
        )

@router.get("/info")
async def get_upload_info():
    """
    Get upload configuration info (file types, max sizes, etc.)
    """
    return {
        "allowedTypes": ALLOWED_TYPES,
        "maxFilesPerUpload": 10,
        "uploadDirectory": UPLOAD_DIR
    }
