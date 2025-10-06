from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base

class Submission(Base):
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, index=True)
    # Google Drive file ID for the submission
    file_id = Column(String, nullable=False)
    file_name = Column(String, nullable=False)
    file_url = Column(String, nullable=False)  # Google Drive shareable link
    file_mime_type = Column(String, nullable=True)  # MIME type of the file
    notes = Column(Text, nullable=True) # Optional notes from the student
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Grading fields
    grade = Column(Float, nullable=True)  # Grade out of 100
    feedback = Column(Text, nullable=True)  # Teacher feedback
    graded_at = Column(DateTime(timezone=True), nullable=True)
    graded_by = Column(Integer, ForeignKey("users.id"), nullable=True)  # Teacher who graded it
    
    # Security fields
    is_shared = Column(Boolean, default=False)  # Track if student shared the assignment
    access_token = Column(String, nullable=True)  # Unique token for secure access

    # Foreign Key to link to the assignment
    assignment_id = Column(Integer, ForeignKey("assignments.id"), nullable=False)
    # Foreign Key to link to the user (student) who submitted it
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # SQLAlchemy relationships
    assignment = relationship("Assignment")
    student = relationship("User", foreign_keys=[student_id])
    grader = relationship("User", foreign_keys=[graded_by])