from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base

class StudyMaterial(Base):
    __tablename__ = "study_materials"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    file_id = Column(String, nullable=False)  # Google Drive file ID
    file_name = Column(String, nullable=False)
    file_url = Column(String, nullable=False)  # Google Drive shareable link
    file_type = Column(String, nullable=True)  # pdf, doc, ppt, etc.
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Folder organization
    folder_name = Column(String, nullable=True)  # Group materials under topics/chapters
    order_index = Column(Integer, default=0)  # For ordering within folder
    
    # Foreign Keys
    class_id = Column(Integer, ForeignKey("classes.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # Teacher who uploaded

    # SQLAlchemy relationships
    owner_class = relationship("Class", back_populates="study_materials")
    author = relationship("User")
