from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app import database, models, dependencies
from app.schemas import submission_schema
from app.models.user_model import UserRole

router = APIRouter(
    prefix="/submissions",
    tags=["Submissions"]
)

@router.post("/", response_model=submission_schema.SubmissionOut, status_code=status.HTTP_201_CREATED)
def create_submission(
    assignment_id: int,
    submission: submission_schema.SubmissionCreate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Create a new submission for an assignment.
    Only a student enrolled in the class of the assignment can submit.
    """
    assignment = db.query(models.Assignment).filter(models.Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")

    # User must be a student and must be enrolled in the assignment's class
    if current_user.role != UserRole.student or assignment.owner_class not in current_user.enrolled_classes:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to submit to this assignment."
        )

    db_submission = models.Submission(
        **submission.model_dump(),
        assignment_id=assignment_id,
        student_id=current_user.id
    )
    db.add(db_submission)
    db.commit()
    db.refresh(db_submission)
    return db_submission

@router.get("/assignment/{assignment_id}", response_model=List[submission_schema.SubmissionOut])
def get_submissions_for_assignment(
    assignment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get all submissions for a specific assignment.
    - Admins can see all submissions.
    - Teachers can only see submissions for assignments in their classes.
    """
    assignment = db.query(models.Assignment).filter(models.Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and assignment.owner_class in current_user.teaching_classes)

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view submissions for this assignment."
        )

    return assignment.submissions