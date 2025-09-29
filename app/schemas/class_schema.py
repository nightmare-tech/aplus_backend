from pydantic import BaseModel
from typing import List
from .user_schema import UserOut # To display teacher info

# Base schema for a Class
class ClassBase(BaseModel):
    name: str
    description: str | None = None

# Schema for creating a new Class
class ClassCreate(ClassBase):
    pass

# Schema for reading/returning a Class from the API
class ClassOut(ClassBase):
    id: int
    teachers: List[UserOut] = [] # Display a list of teachers for the class

    class Config:
        orm_mode = True