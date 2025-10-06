from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import secrets
from datetime import datetime

from app import database, models, dependencies
from app.schemas import submission_schema
from app.models.user_model import UserRole
from app.services.sharing_detection_service import SharingDetectionService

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
    Create a new submission for an assignment with automatic sharing detection.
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

    # Check if due date has passed and late submissions are not allowed
    if assignment.due_date and datetime.now() > assignment.due_date and not assignment.allow_late_submissions:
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

    db_submission = models.Submission(
        **submission.model_dump(),
        assignment_id=assignment_id,
        student_id=current_user.id,
        access_token=access_token
    )
    db.add(db_submission)
    db.commit()
    db.refresh(db_submission)

    # Run automatic sharing detection
    sharing_service = SharingDetectionService(db)
    is_flagged = sharing_service.auto_detect_and_flag(db_submission.id)
    
    if is_flagged:
        # Log the detection for review
        print(f"⚠️  Potential sharing detected for submission {db_submission.id} by {current_user.first_name} {current_user.last_name}")

    return db_submission

@router.get("/assignment/{assignment_id}/sharing-report")
def get_sharing_report(
    assignment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get a comprehensive sharing detection report for an assignment.
    Only accessible by teachers and admins.
    """
    assignment = db.query(models.Assignment).filter(models.Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and assignment.owner_class in current_user.teaching_classes)

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view sharing reports for this assignment."
        )

    sharing_service = SharingDetectionService(db)
    report = sharing_service.generate_sharing_report(assignment_id)
    
    return report

@router.get("/assignment/{assignment_id}/suspicious")
def get_suspicious_submissions(
    assignment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get submissions flagged as suspicious or potentially shared.
    """
    assignment = db.query(models.Assignment).filter(models.Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and assignment.owner_class in current_user.teaching_classes)

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view suspicious submissions."
        )

    # Get submissions flagged as shared
    suspicious_submissions = db.query(models.Submission).filter(
        models.Submission.assignment_id == assignment_id,
        models.Submission.is_shared == True
    ).all()

    return suspicious_submissions

@router.post("/{submission_id}/flag-sharing")
def flag_submission_as_shared(
    submission_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Manually flag a submission as shared.
    """
    db_submission = db.query(models.Submission).filter(models.Submission.id == submission_id).first()
    if not db_submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    assignment = db_submission.assignment
    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and assignment.owner_class in current_user.teaching_classes)

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to flag this submission."
        )

    # Flag the submission
    db_submission.is_shared = True
    db.commit()

    return {"message": "Submission flagged as shared", "submission_id": submission_id}

@router.post("/{submission_id}/unflag-sharing")
def unflag_submission(
    submission_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Remove the sharing flag from a submission.
    """
    db_submission = db.query(models.Submission).filter(models.Submission.id == submission_id).first()
    if not db_submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    assignment = db_submission.assignment
    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and assignment.owner_class in current_user.teaching_classes)

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to unflag this submission."
        )

    # Remove the flag
    db_submission.is_shared = False
    db.commit()

    return {"message": "Sharing flag removed", "submission_id": submission_id}

@router.get("/assignment/{assignment_id}/similarity-check")
def check_submission_similarity(
    assignment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Run similarity check on all submissions for an assignment.
    """
    assignment = db.query(models.Assignment).filter(models.Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and assignment.owner_class in current_user.teaching_classes)

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to run similarity checks."
        )

    sharing_service = SharingDetectionService(db)
    suspicious_patterns = sharing_service.detect_suspicious_patterns(assignment_id)
    
    return {
        "assignment_id": assignment_id,
        "suspicious_patterns": suspicious_patterns,
        "check_timestamp": datetime.now().isoformat()
    }
