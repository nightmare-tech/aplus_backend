from pydantic import BaseModel, EmailStr
from app.models.user_model import UserRole

class UserBase(BaseModel):
    email: EmailStr
    first_name: str
    last_name: str


class UserCreate(UserBase):
    password: str

class UserOut(UserBase):
    id: int
    role: UserRole

    class Config:
        # This tells Pydantic to read the data even if it is not a dict,
        # but an ORM model (or any other arbitrary object with attributes).
        orm_mode = True

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserCreate(UserBase):
    role: UserRole