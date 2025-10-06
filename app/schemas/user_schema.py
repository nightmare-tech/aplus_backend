from pydantic import BaseModel, EmailStr
from ..models.user_model import UserRole
from typing import Optional

class UserBase(BaseModel):
    email: EmailStr
    first_name: str
    last_name: str
    role: UserRole # Added role here to be available for creation
    student_id: Optional[str] = None
    phone_number: Optional[str] = None
    
class UserCreate(UserBase):
    password: str

class UserOut(UserBase):
    id: int

    class Config:
        from_attributes = True

# Schema for updating user
class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone_number: Optional[str] = None
    student_id: Optional[str] = None
    role: Optional[UserRole] = None

# Schema for login
class UserLogin(BaseModel):
    email: EmailStr
    password: str
    