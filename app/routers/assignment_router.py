from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app import database, models, dependencies
from app.schemas import assignment_schema
from app.models.user_model import UserRole

router = APIRouter(
    prefix="/assignments",
    tags=["Assignments"]
)

@router.post("/", response_model=assignment_schema.AssignmentOut, status_code=status.HTTP_201_CREATED)
def create_assignment_for_class(
    class_id: int, # query parameter
    assignment: assignment_schema.AssignmentCreate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Create a new assignment for a specific class.
    - Admins can create an assignment for any class.
    - Teachers can only create assignments for classes they teach.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and db_class in current_user.teaching_classes)

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to create assignments for this class."
        )

    db_assignment = models.Assignment(
        **assignment.model_dump(),
        class_id=class_id,
        author_id=current_user.id
    )

    db.add(db_assignment)
    db.commit()
    db.refresh(db_assignment)
    return db_assignment

@router.get("/{class_id}/assignments", response_model=List[assignment_schema.AssignmentOut])
def get_assignments_for_class(
    class_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get all assignments for a specific class.
    - Admins can see assignments for any class.
    - Teachers can see assignments for classes they teach.
    - Students can see assignments for classes they are enrolled in.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and db_class in current_user.teaching_classes)
    is_student_in_class = (current_user.role == UserRole.student and db_class in current_user.enrolled_classes)

    if not (is_admin or is_teacher_of_class or is_student_in_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view assignments for this class."
        )

    return db_class.assignments