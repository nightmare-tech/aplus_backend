from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app import database, models, dependencies
from app.schemas import announcement_schema
from app.models.user_model import UserRole

router = APIRouter(
    prefix="/announcements",
    tags=["Announcements"]
)

@router.get("/class/{class_id}", response_model=List[announcement_schema.AnnouncementOut])
def get_announcements_for_class(
    class_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get all announcements for a specific class.
    Permissions are checked based on the user's association with the class.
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
            detail="You do not have permission to view announcements for this class."
        )

    return db_class.announcements

@router.post("/class/{class_id}", response_model=announcement_schema.AnnouncementOut, status_code=status.HTTP_201_CREATED)
def create_announcement_for_class(
    class_id: int,
    announcement: announcement_schema.AnnouncementCreate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Create a new announcement for a specific class.
    - Admins or teachers of the class can create announcements.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and db_class in current_user.teaching_classes)

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to create announcements for this class."
        )

    db_announcement = models.Announcement(
        **announcement.model_dump(),
        class_id=class_id,
        author_id=current_user.id
    )

    db.add(db_announcement)
    db.commit()
    db.refresh(db_announcement)
    return db_announcement

@router.put("/{announcement_id}", response_model=announcement_schema.AnnouncementOut)
def update_announcement(
    announcement_id: int,
    announcement_update: announcement_schema.AnnouncementUpdate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Update an announcement.
    - Admins can update any announcement.
    - Teachers can only update announcements they created.
    """
    db_announcement = db.query(models.Announcement).filter(models.Announcement.id == announcement_id).first()
    if not db_announcement:
        raise HTTPException(status_code=404, detail="Announcement not found")

    is_admin = current_user.role == UserRole.admin
    is_author = db_announcement.author_id == current_user.id

    if not (is_admin or is_author):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this announcement."
        )

    update_data = announcement_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_announcement, field, value)

    db.commit()
    db.refresh(db_announcement)
    return db_announcement

@router.delete("/{announcement_id}")
def delete_announcement(
    announcement_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Delete an announcement.
    - Admins can delete any announcement.
    - Teachers can only delete announcements they created.
    """
    db_announcement = db.query(models.Announcement).filter(models.Announcement.id == announcement_id).first()
    if not db_announcement:
        raise HTTPException(status_code=404, detail="Announcement not found")

    is_admin = current_user.role == UserRole.admin
    is_author = db_announcement.author_id == current_user.id

    if not (is_admin or is_author):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this announcement."
        )

    db.delete(db_announcement)
    db.commit()
    return {"message": "Announcement deleted successfully"}
