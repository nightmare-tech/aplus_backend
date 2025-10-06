from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any
from datetime import datetime

from app import database, models, dependencies
from app.models.user_model import UserRole
from app.services.watermark_service import WatermarkService

router = APIRouter(
    prefix="/watermark",
    tags=["Watermarking"]
)

@router.get("/assignment/{assignment_id}/watermark-data")
def get_assignment_watermark_data(
    assignment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get watermark data for an assignment.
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
            detail="You do not have permission to access watermark data for this assignment."
        )

    watermark_service = WatermarkService(db)
    watermark_data = watermark_service.generate_watermark_data(assignment, current_user)
    
    return watermark_data

@router.get("/assignment/{assignment_id}/watermarked-url")
def get_watermarked_assignment_url(
    assignment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get watermarked URL for an assignment.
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
            detail="You do not have permission to access watermarked URLs for this assignment."
        )

    watermark_service = WatermarkService(db)
    watermarked_url = watermark_service.create_watermarked_assignment_url(assignment, current_user)
    
    return {
        "assignment_id": assignment_id,
        "watermarked_url": watermarked_url,
        "original_url": assignment.google_drive_file_url if assignment.has_google_drive_file else None,
        "has_watermark": True
    }

@router.get("/assignment/{assignment_id}/watermark-overlay")
def get_watermark_overlay(
    assignment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get HTML watermark overlay for assignment display.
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
            detail="You do not have permission to access watermark overlays for this assignment."
        )

    watermark_service = WatermarkService(db)
    overlay_html = watermark_service.generate_watermark_overlay(assignment, current_user)
    
    return {
        "assignment_id": assignment_id,
        "overlay_html": overlay_html,
        "watermark_data": watermark_service.generate_watermark_data(assignment, current_user)
    }

@router.get("/assignment/{assignment_id}/watermark-metadata")
def get_watermark_metadata(
    assignment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get watermark metadata for file headers and properties.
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
            detail="You do not have permission to access watermark metadata for this assignment."
        )

    watermark_service = WatermarkService(db)
    metadata = watermark_service.create_watermark_metadata(assignment, current_user)
    
    return metadata

@router.post("/validate-access")
def validate_watermark_access(
    watermark_id: str,
    access_token: str,
    db: Session = Depends(database.get_db)
):
    """
    Validate watermark access (for external access validation)
    """
    watermark_service = WatermarkService(db)
    is_valid = watermark_service.validate_watermark_access(watermark_id, access_token)
    
    return {
        "valid": is_valid,
        "watermark_id": watermark_id,
        "timestamp": datetime.now().isoformat()
    }

@router.get("/assignment/{assignment_id}/security-info")
def get_assignment_security_info(
    assignment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get security information for an assignment.
    """
    assignment = db.query(models.Assignment).filter(models.Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")

    # Students can only see basic security info
    if current_user.role == UserRole.student:
        return {
            "assignment_id": assignment_id,
            "title": assignment.title,
            "is_watermarked": True,
            "security_level": "HIGH",
            "organization": "A+ Academy",
            "confidentiality_notice": "This assignment is confidential and should not be shared outside the organization."
        }

    # Teachers and admins get full security info
    watermark_service = WatermarkService(db)
    watermark_data = watermark_service.generate_watermark_data(assignment, current_user)
    
    return {
        "assignment_id": assignment_id,
        "title": assignment.title,
        "is_watermarked": True,
        "security_level": watermark_data['security_level'],
        "organization": watermark_data['organization_info'],
        "watermark_id": watermark_data['watermark_id'],
        "access_token": watermark_data['access_token'][:8] + "...",
        "created_at": watermark_data['created_at'],
        "expires_at": watermark_data['expires_at'],
        "confidentiality_notice": "This assignment is confidential and should not be shared outside the organization."
    }
