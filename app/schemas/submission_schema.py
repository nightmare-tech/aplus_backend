from pydantic import BaseModel, HttpUrl
from datetime import datetime
from .user_schema import UserOut # To show who submitted
from typing import Optional

# Base schema with fields a user provides
class SubmissionBase(BaseModel):
    file_id: str  # Google Drive file ID
    file_name: str
    file_url: HttpUrl # Pydantic will validate this is a valid URL
    file_mime_type: str | None = None  # MIME type of the file
    notes: str | None = None

# Schema for creating a new submission
class SubmissionCreate(SubmissionBase):
    pass

# Schema for grading a submission
class SubmissionGrade(BaseModel):
    grade: float  # Grade out of 100
    feedback: str | None = None

# Schema for returning a submission from the API
class SubmissionOut(SubmissionBase):
    id: int
    submitted_at: datetime
    student: UserOut # Show the student who submitted it
    grade: Optional[float] = None
    feedback: Optional[str] = None
    graded_at: Optional[datetime] = None
    grader: Optional[UserOut] = None
    is_shared: bool = False

    class Config:
        from_attributes = True