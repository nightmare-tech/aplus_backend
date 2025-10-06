from pydantic import BaseModel
from typing import List, Optional
from .user_schema import UserOut # To display teacher info

# Base schema for a Class
class ClassBase(BaseModel):
    name: str
    description: str | None = None

# Schema for creating a new Class
class ClassCreate(ClassBase):
    teacher_ids: Optional[List[int]] = []
    student_ids: Optional[List[int]] = []

# Schema for updating a Class
class ClassUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

# Schema for reading/returning a Class from the API
class ClassOut(ClassBase):
    id: int
    teachers: List[UserOut] = []
    students: List[UserOut] = []
    
    class Config:
        from_attributes = True