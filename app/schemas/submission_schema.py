from pydantic import BaseModel, HttpUrl
from datetime import datetime
from .user_schema import UserOut # To show who submitted

# Base schema with fields a user provides
class SubmissionBase(BaseModel):
    file_url: HttpUrl # Pydantic will validate this is a valid URL
    notes: str | None = None

# Schema for creating a new submission
class SubmissionCreate(SubmissionBase):
    pass

# Schema for returning a submission from the API
class SubmissionOut(SubmissionBase):
    id: int
    submitted_at: datetime
    student: UserOut # Show the student who submitted it

    class Config:
        from_attributes = True