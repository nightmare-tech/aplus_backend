from pydantic import BaseModel, HttpUrl
from datetime import datetime
from .user_schema import UserOut
from typing import Optional

# Base schema with fields a user provides
class StudyMaterialBase(BaseModel):
    title: str
    description: str | None = None
    file_id: str  # Google Drive file ID
    file_name: str
    file_url: HttpUrl
    file_type: str | None = None
    folder_name: str | None = None
    order_index: int = 0

# Schema for creating a new study material
class StudyMaterialCreate(StudyMaterialBase):
    pass

# Schema for updating a study material
class StudyMaterialUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    folder_name: str | None = None
    order_index: int | None = None

# Schema for returning a study material from the API
class StudyMaterialOut(StudyMaterialBase):
    id: int
    created_at: datetime
    author: UserOut

    class Config:
        from_attributes = True

# Schema for folder organization
class StudyMaterialFolder(BaseModel):
    folder_name: str
    materials: list[StudyMaterialOut]
