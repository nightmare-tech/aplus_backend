from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta

from app import database, models, dependencies
from app.schemas import token_schema, user_schema
from app.services import auth_service
from app.config import settings

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

@router.post("/users/", response_model=user_schema.UserOut)
def create_new_user(
    user: user_schema.UserCreate, 
    db: Session = Depends(database.get_db),
    current_admin: models.User = Depends(dependencies.get_current_admin_user) # Ensure only admins can create users
):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    return auth_service.create_user(db=db, user=user)

@router.get("/users/", response_model=list[user_schema.UserOut])
def get_all_users(
    role: str = None,
    db: Session = Depends(database.get_db),
    current_admin: models.User = Depends(dependencies.get_current_admin_user)
):
    """
    Get a list of all users. Only accessible by an admin.
    Optionally filter by role (admin, teacher, student).
    """
    query = db.query(models.User)
    if role:
        query = query.filter(models.User.role == role)
    users = query.all()
    return users

@router.get("/users/students", response_model=list[user_schema.UserOut])
def get_students(
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get a list of all students. Accessible by teachers and admins.
    """
    # Check if user is admin or teacher
    if current_user.role not in ["admin", "teacher"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only teachers and admins can view students"
        )
    
    students = db.query(models.User).filter(models.User.role == "student").all()
    return students

@router.put("/users/{user_id}", response_model=user_schema.UserOut)
def update_user(
    user_id: int,
    user_update: user_schema.UserUpdate,
    db: Session = Depends(database.get_db),
    current_admin: models.User = Depends(dependencies.get_current_admin_user)
):
    """
    Update user information. Only accessible by an admin.
    """
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    update_data = user_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_user, field, value)
    
    db.commit()
    db.refresh(db_user)
    return db_user

@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(database.get_db),
    current_admin: models.User = Depends(dependencies.get_current_admin_user)
):
    """
    Delete a user. Only accessible by an admin.
    """
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if user is trying to delete themselves
    if db_user.id == current_admin.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    
    try:
        # Handle related records before deleting the user
        # Delete assignments created by this user
        from app.models.assignment_model import Assignment
        assignments = db.query(Assignment).filter(Assignment.author_id == user_id).all()
        for assignment in assignments:
            # Delete submissions for these assignments first
            from app.models.submission_model import Submission
            db.query(Submission).filter(Submission.assignment_id == assignment.id).delete()
            # Then delete the assignment
            db.delete(assignment)
        
        # Delete submissions by this user
        from app.models.submission_model import Submission
        db.query(Submission).filter(Submission.student_id == user_id).delete()
        
        # Remove user from class associations
        from app.models.class_model import teacher_class_association, student_class_association
        db.execute(teacher_class_association.delete().where(teacher_class_association.c.user_id == user_id))
        db.execute(student_class_association.delete().where(student_class_association.c.user_id == user_id))
        
        # Finally delete the user
        db.delete(db_user)
        db.commit()
        
        return {"message": "User deleted successfully"}
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete user: {str(e)}")

@router.post("/token", response_model=token_schema.Token)
def login_for_access_token(db: Session = Depends(database.get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not auth_service.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth_service.create_access_token(
        data={"sub": user.email, "role": user.role.value}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=user_schema.UserOut)
def get_current_user_info(current_user: models.User = Depends(dependencies.get_current_user)):
    """
    Get current user information.
    """
    return current_user
