from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from .user_schema import UserOut

class AnnouncementBase(BaseModel):
    title: str
    content: str

class AnnouncementCreate(AnnouncementBase):
    pass

class AnnouncementUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None

class AnnouncementOut(AnnouncementBase):
    id: int
    created_at: datetime
    updated_at: datetime
    author: UserOut
    
    class Config:
        from_attributes = True
