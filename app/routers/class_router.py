from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app import database, models, dependencies
from app.schemas import class_schema

from app.models.user_model import UserRole


router = APIRouter(
    prefix="/classes",
    tags=["Classes"]
)

@router.post("/", response_model=class_schema.ClassOut, status_code=status.HTTP_201_CREATED)
def create_class(
    class_in: class_schema.ClassCreate,
    db: Session = Depends(database.get_db),
    current_admin: models.User = Depends(dependencies.get_current_admin_user) # Only admins can create classes
):
    """
    Create a new class. Only accessible by an admin.
    """
    db_class = models.Class(**class_in.dict())
    db.add(db_class)
    db.commit()
    db.refresh(db_class)
    return db_class

@router.get("/", response_model=List[class_schema.ClassOut])
def get_classes(
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get a list of classes.
    - Admins see all classes.
    - Teachers see only the classes they are assigned to.
    - Students see only the classes they are enrolled in.
    """
    # If the user is an admin, return all classes
    if current_user.role == UserRole.admin:
        classes = db.query(models.Class).all()
        return classes
    
    # If the user is a teacher, return only their assigned classes
    if current_user.role == UserRole.teacher:
        return current_user.teaching_classes

    # If the user is a student, return only their enrolled classes
    if current_user.role == UserRole.student:
        return current_user.enrolled_classes
        
    # If for some reason a user has a different role or no role, deny access.
    # This is good practice for security.
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to view this resource."
    )


@router.get("/{class_id}", response_model=class_schema.ClassOut)
def get_single_class(
    class_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get details of a single class with strict permissions.
    - Admins can see any class.
    - Teachers and Students can only see classes they are associated with.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()

    if not db_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")

    # Admins can see any class
    if current_user.role == UserRole.admin:
        return db_class

    # Teachers can only see classes they teach
    if current_user.role == UserRole.teacher and db_class in current_user.teaching_classes:
        return db_class

    # Students can only see classes they are enrolled in
    if current_user.role == UserRole.student and db_class in current_user.enrolled_classes:
        return db_class

    # If none of the above conditions are met, the user is not authorized
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission to view this class")


@router.post("/{class_id}/teachers/{teacher_id}", response_model=class_schema.ClassOut)
def assign_teacher_to_class(
    class_id: int,
    teacher_id: int,
    db: Session = Depends(database.get_db),
    current_admin: models.User = Depends(dependencies.get_current_admin_user)
):
    """
    Assign a teacher to a class. Only accessible by an admin.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")

    teacher = db.query(models.User).filter(models.User.id == teacher_id).first()
    if not teacher or teacher.role != UserRole.teacher:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Teacher not found or user is not a teacher")

    db_class.teachers.append(teacher)
    db.commit()
    db.refresh(db_class)

    return db_class



@router.post("/{class_id}/students/{student_id}", response_model=class_schema.ClassOut)
def enroll_student_in_class(
    class_id: int,
    student_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Enroll a student in a class.
    - Admins can enroll any student in any class.
    - Teachers can only enroll students in classes they teach.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")

    student = db.query(models.User).filter(models.User.id == student_id).first()
    if not student or student.role != UserRole.student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found or user is not a student")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and db_class in current_user.teaching_classes)

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to enroll students in this class."
        )

    db_class.students.append(student)
    db.commit()
    db.refresh(db_class)

    return db_class