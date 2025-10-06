from pydantic import BaseModel
from datetime import datetime
from .user_schema import UserOut # To display the author's info

# Base schema with common fields
class AssignmentBase(BaseModel):
    title: str
    description: str | None = None
    due_date: datetime | None = None

# Schema for creating a new assignment
# The class_id will be taken from the URL path, not the request body
class AssignmentCreate(AssignmentBase):
    pass

# Schema for returning an assignment from the API
class AssignmentOut(AssignmentBase):
    id: int
    created_at: datetime
    class_id: int
    author: UserOut # Display the full author object

    class Config:
        from_attributes = True 