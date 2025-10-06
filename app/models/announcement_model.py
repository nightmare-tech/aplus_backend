from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base

class Announcement(Base):
    __tablename__ = "announcements"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Foreign Key to link to the class
    class_id = Column(Integer, ForeignKey("classes.id"), nullable=False)
    # Foreign Key to link to the user (teacher/admin) who created it
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # SQLAlchemy relationships
    owner_class = relationship("Class")
    author = relationship("User")
