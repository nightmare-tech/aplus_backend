from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import secrets
from datetime import datetime, timezone

from app import database, models, dependencies
from app.schemas import submission_schema
from app.models.user_model import UserRole
from app.models.class_model import student_class_association, teacher_class_association

router = APIRouter(
    prefix="/submissions",
    tags=["Submissions"]
)

def is_student_enrolled_in_class(db: Session, student_id: int, class_id: int) -> bool:
    """Check if a student is enrolled in a specific class."""
    return db.query(student_class_association).filter(
        student_class_association.c.user_id == student_id,
        student_class_association.c.class_id == class_id
    ).first() is not None

def is_user_teacher_of_class(db: Session, teacher_id: int, class_id: int) -> bool:
    """Check if a teacher teaches a specific class."""
    return db.query(teacher_class_association).filter(
        teacher_class_association.c.user_id == teacher_id,
        teacher_class_association.c.class_id == class_id
    ).first() is not None

@router.post("", response_model=submission_schema.SubmissionOut, status_code=status.HTTP_201_CREATED)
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
    if current_user.role != UserRole.student:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can submit assignments."
        )
    
    # Check if student is enrolled in the class
    class_id = assignment.class_id
    if not is_student_enrolled_in_class(db, current_user.id, class_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not enrolled in this class."
        )

    # Check if due date has passed and late submissions are not allowed
    if assignment.due_date and datetime.now(timezone.utc) > assignment.due_date and not assignment.allow_late_submissions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Assignment due date has passed and late submissions are not allowed."
        )

    # Check if student has already submitted the maximum number of attempts
    existing_submissions = db.query(models.Submission).filter(
        models.Submission.assignment_id == assignment_id,
        models.Submission.student_id == current_user.id
    ).count()

    if existing_submissions >= assignment.max_attempts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum number of submissions ({assignment.max_attempts}) reached for this assignment."
        )

    # Generate unique access token for security
    access_token = secrets.token_urlsafe(32)

    # Convert HttpUrl to string for database storage
    submission_data = submission.model_dump()
    if 'file_url' in submission_data and hasattr(submission_data['file_url'], '__str__'):
        submission_data['file_url'] = str(submission_data['file_url'])

    db_submission = models.Submission(
        **submission_data,
        assignment_id=assignment_id,
        student_id=current_user.id,
        access_token=access_token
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
    is_teacher_of_class = (current_user.role == UserRole.teacher and is_user_teacher_of_class(db, current_user.id, assignment.class_id))

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view submissions for this assignment."
        )

    return assignment.submissions

@router.put("/{submission_id}/grade", response_model=submission_schema.SubmissionOut)
def grade_submission(
    submission_id: int,
    grade_data: submission_schema.SubmissionGrade,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Grade a submission.
    - Only admins or teachers of the class can grade submissions.
    """
    db_submission = db.query(models.Submission).filter(models.Submission.id == submission_id).first()
    if not db_submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    assignment = db_submission.assignment
    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and is_user_teacher_of_class(db, current_user.id, assignment.class_id))

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to grade this submission."
        )

    # Update grading information
    db_submission.grade = grade_data.grade
    db_submission.feedback = grade_data.feedback
    db_submission.graded_at = datetime.now(timezone.utc)
    db_submission.graded_by = current_user.id

    db.commit()
    db.refresh(db_submission)
    return db_submission

@router.get("/student/me/assignments/{assignment_id}", response_model=submission_schema.SubmissionOut)
def get_my_submission(
    assignment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get the current user's submission for an assignment.
    - Only students can view their own submissions.
    """
    if current_user.role != UserRole.student:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can view their own submissions."
        )

    assignment = db.query(models.Assignment).filter(models.Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")

    # Check if student is enrolled in the class
    class_id = assignment.class_id
    if not is_student_enrolled_in_class(db, current_user.id, class_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not enrolled in this class."
        )

    db_submission = db.query(models.Submission).filter(
        models.Submission.assignment_id == assignment_id,
        models.Submission.student_id == current_user.id
    ).first()

    if not db_submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    return db_submission

@router.get("/student/{student_id}/assignments/{assignment_id}", response_model=submission_schema.SubmissionOut)
def get_student_submission(
    student_id: int,
    assignment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get a specific student's submission for an assignment.
    - Students can only view their own submissions.
    - Teachers and admins can view any student's submission.
    """
    assignment = db.query(models.Assignment).filter(models.Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and is_user_teacher_of_class(db, current_user.id, assignment.class_id))
    is_student_owning = (current_user.role == UserRole.student and current_user.id == student_id)

    if not (is_admin or is_teacher_of_class or is_student_owning):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this submission."
        )

    db_submission = db.query(models.Submission).filter(
        models.Submission.assignment_id == assignment_id,
        models.Submission.student_id == student_id
    ).first()

    if not db_submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    return db_submission

@router.post("/{submission_id}/report-sharing")
def report_sharing(
    submission_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Report that a submission has been shared inappropriately.
    - Only teachers and admins can report sharing.
    """
    db_submission = db.query(models.Submission).filter(models.Submission.id == submission_id).first()
    if not db_submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    assignment = db_submission.assignment
    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and is_user_teacher_of_class(db, current_user.id, assignment.class_id))

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to report sharing for this submission."
        )

    # Mark submission as shared
    db_submission.is_shared = True
    db.commit()

    return {"message": "Submission marked as shared. Student will be notified."}