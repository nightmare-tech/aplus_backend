from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base

class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    description = Column(Text, nullable=True)
    due_date = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Google Drive integration
    has_google_drive_file = Column(Boolean, default=False)
    google_drive_file_id = Column(String, nullable=True)
    google_drive_file_name = Column(String, nullable=True)
    google_drive_file_url = Column(String, nullable=True)
    
    # Security settings
    allow_late_submissions = Column(Boolean, default=True)
    max_attempts = Column(Integer, default=1)  # How many times student can submit

    # Foreign Key to link to the class
    class_id = Column(Integer, ForeignKey("classes.id"), nullable=False)
    # Foreign Key to link to the user (teacher) who created it
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # SQLAlchemy relationships
    owner_class = relationship("Class")
    author = relationship("User")
    submissions = relationship("Submission", back_populates="assignment")