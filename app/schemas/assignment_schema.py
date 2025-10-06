from pydantic import BaseModel, HttpUrl
from datetime import datetime
from .user_schema import UserOut # To display the author's info
from typing import Optional

# Base schema with common fields
class AssignmentBase(BaseModel):
    title: str
    description: str | None = None
    due_date: datetime | None = None

# Schema for creating a new assignment
class AssignmentCreate(AssignmentBase):
    # Google Drive integration
    has_google_drive_file: bool = False
    google_drive_file_id: str | None = None
    google_drive_file_name: str | None = None
    google_drive_file_url: str | None = None
    
    # Security settings
    allow_late_submissions: bool = True
    max_attempts: int = 1

# Schema for updating an assignment
class AssignmentUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    due_date: datetime | None = None
    allow_late_submissions: bool | None = None
    max_attempts: int | None = None

# Schema for returning an assignment from the API
class AssignmentOut(AssignmentBase):
    id: int
    created_at: datetime
    class_id: int
    author: UserOut # Display the full author object
    
    # Google Drive fields
    has_google_drive_file: bool = False
    google_drive_file_id: Optional[str] = None
    google_drive_file_name: Optional[str] = None
    google_drive_file_url: Optional[str] = None
    
    # Security settings
    allow_late_submissions: bool = True
    max_attempts: int = 1

    class Config:
        from_attributes = True 