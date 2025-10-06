from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import secrets

from app import database, models, dependencies
from app.schemas import study_material_schema
from app.models.user_model import UserRole

router = APIRouter(
    prefix="/study-materials",
    tags=["Study Materials"]
)

@router.post("/class/{class_id}", response_model=study_material_schema.StudyMaterialOut, status_code=status.HTTP_201_CREATED)
def create_study_material(
    class_id: int,
    material: study_material_schema.StudyMaterialCreate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Create a new study material for a specific class.
    - Only admins or teachers of the class can create study materials.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and db_class in current_user.teaching_classes)

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to create study materials for this class."
        )

    # Convert HttpUrl to string for database storage
    material_data = material.model_dump()
    if 'file_url' in material_data and hasattr(material_data['file_url'], '__str__'):
        material_data['file_url'] = str(material_data['file_url'])
    
    db_material = models.StudyMaterial(
        **material_data,
        class_id=class_id,
        author_id=current_user.id
    )

    db.add(db_material)
    db.commit()
    db.refresh(db_material)
    return db_material

@router.get("/class/{class_id}", response_model=List[study_material_schema.StudyMaterialOut])
def get_study_materials_for_class(
    class_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get all study materials for a specific class.
    - Students enrolled in the class can view materials.
    - Teachers and admins can view all materials.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and db_class in current_user.teaching_classes)
    is_student_enrolled = (current_user.role == UserRole.student and db_class in current_user.enrolled_classes)

    if not (is_admin or is_teacher_of_class or is_student_enrolled):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view study materials for this class."
        )

    return db_class.study_materials

@router.get("/class/{class_id}/folders", response_model=List[study_material_schema.StudyMaterialFolder])
def get_study_materials_by_folders(
    class_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get study materials organized by folders for a specific class.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and db_class in current_user.teaching_classes)
    is_student_enrolled = (current_user.role == UserRole.student and db_class in current_user.enrolled_classes)

    if not (is_admin or is_teacher_of_class or is_student_enrolled):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view study materials for this class."
        )

    # Group materials by folder
    materials = db_class.study_materials
    folders = {}
    
    for material in materials:
        folder_name = material.folder_name or "General"
        if folder_name not in folders:
            folders[folder_name] = []
        folders[folder_name].append(material)
    
    # Convert to list of folders
    folder_list = []
    for folder_name, materials_list in folders.items():
        # Sort materials by order_index
        materials_list.sort(key=lambda x: x.order_index)
        folder_list.append(study_material_schema.StudyMaterialFolder(
            folder_name=folder_name,
            materials=materials_list
        ))
    
    return folder_list

@router.put("/{material_id}", response_model=study_material_schema.StudyMaterialOut)
def update_study_material(
    material_id: int,
    material_update: study_material_schema.StudyMaterialUpdate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Update a study material.
    - Only the author, admins, or teachers of the class can update.
    """
    db_material = db.query(models.StudyMaterial).filter(models.StudyMaterial.id == material_id).first()
    if not db_material:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study material not found")

    is_admin = current_user.role == UserRole.admin
    is_author = db_material.author_id == current_user.id
    is_teacher_of_class = (current_user.role == UserRole.teacher and db_material.owner_class in current_user.teaching_classes)

    if not (is_admin or is_author or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this study material."
        )

    update_data = material_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_material, field, value)

    db.commit()
    db.refresh(db_material)
    return db_material

@router.delete("/{material_id}")
def delete_study_material(
    material_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Delete a study material.
    - Only the author, admins, or teachers of the class can delete.
    """
    db_material = db.query(models.StudyMaterial).filter(models.StudyMaterial.id == material_id).first()
    if not db_material:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study material not found")

    is_admin = current_user.role == UserRole.admin
    is_author = db_material.author_id == current_user.id
    is_teacher_of_class = (current_user.role == UserRole.teacher and db_material.owner_class in current_user.teaching_classes)

    if not (is_admin or is_author or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this study material."
        )

    db.delete(db_material)
    db.commit()
    return {"message": "Study material deleted successfully"}
