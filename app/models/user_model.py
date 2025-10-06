import enum
from sqlalchemy import Column, Integer, String, Boolean, Enum as SQLAlchemyEnum
from sqlalchemy.orm import relationship
from app.database import Base 
from .class_model import teacher_class_association, student_class_association

class UserRole(str, enum.Enum):
    student = "student"
    teacher = "teacher"
    admin = "admin"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    phone_number = Column(String, unique=True, index=True, nullable=True)
    student_id = Column(String, unique=True, index=True, nullable=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(SQLAlchemyEnum(UserRole), nullable=False, default=UserRole.student)
    google_credentials = Column(String, nullable=True)  # Store Google OAuth credentials as JSON

    teaching_classes = relationship(
        "Class",
        secondary=teacher_class_association,
        back_populates="teachers" # Renamed for clarity
    )
    enrolled_classes = relationship(
        "Class",
        secondary=student_class_association,
        back_populates="students"
    )    
    assignments = relationship("Assignment", back_populates="author")
    submissions = relationship("Submission", back_populates="student", foreign_keys="Submission.student_id")
    graded_submissions = relationship("Submission", back_populates="grader", foreign_keys="Submission.graded_by")
    # announcements = relationship("Announcement", back_populates="author")  # Commented out - table doesn't exist
