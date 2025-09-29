from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base

class Submission(Base):
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, index=True)
    # This will eventually be the URL to the file on Vercel Blob
    file_url = Column(String, nullable=False)
    notes = Column(Text, nullable=True) # Optional notes from the student
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())

    # Foreign Key to link to the assignment
    assignment_id = Column(Integer, ForeignKey("assignments.id"), nullable=False)
    # Foreign Key to link to the user (student) who submitted it
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # SQLAlchemy relationships
    assignment = relationship("Assignment")
    student = relationship("User")