from sqlalchemy import Column, Integer, String, Table, ForeignKey
from sqlalchemy.orm import relationship
from ..database import Base

# Association table for TEACHERS and Classes
teacher_class_association = Table(
    'teacher_class_association',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id'), primary_key=True),
    Column('class_id', Integer, ForeignKey('classes.id'), primary_key=True)
)

# Association table for STUDENTS and Classes 
student_class_association = Table(
    'student_class_association',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id'), primary_key=True),
    Column('class_id', Integer, ForeignKey('classes.id'), primary_key=True)
)


class Class(Base):
    __tablename__ = "classes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    description = Column(String, nullable=True)

    # Relationship to teachers
    teachers = relationship(
        "User",
        secondary=teacher_class_association,
        back_populates="teaching_classes" # Renamed for clarity
    )

    # Relationship to students 
    students = relationship(
        "User",
        secondary=student_class_association,
        back_populates="enrolled_classes"
    )
    assignments = relationship("Assignment", back_populates="owner_class")
    announcements = relationship("Announcement", back_populates="owner_class")
    study_materials = relationship("StudyMaterial", back_populates="owner_class")