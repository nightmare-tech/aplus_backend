from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app import database, models, dependencies
from app.schemas import class_schema, assignment_schema  # Added assignment_schema
from app.models.user_model import UserRole


router = APIRouter(
    prefix="/classes",
    tags=["Classes"]
)

@router.post("/", response_model=class_schema.ClassOut, status_code=status.HTTP_201_CREATED)
def create_class(
    class_in: class_schema.ClassCreate,
    db: Session = Depends(database.get_db),
    current_admin: models.User = Depends(dependencies.get_current_admin_user)
):
    """
    Create a new class and optionally assign teachers and students.
    """
    class_dict = class_in.model_dump(exclude={"teacher_ids", "student_ids"})
    db_class = models.Class(**class_dict)
    
    if class_in.teacher_ids:
        teachers = db.query(models.User).filter(
            models.User.id.in_(class_in.teacher_ids),
            models.User.role == UserRole.teacher
        ).all()
        if len(teachers) != len(set(class_in.teacher_ids)):
            raise HTTPException(status_code=404, detail="One or more teachers not found or user is not a teacher")
        db_class.teachers.extend(teachers)

    if class_in.student_ids:
        students = db.query(models.User).filter(
            models.User.id.in_(class_in.student_ids),
            models.User.role == UserRole.student
        ).all()
        if len(students) != len(set(class_in.student_ids)):
            raise HTTPException(status_code=404, detail="One or more students not found or user is not a student")
        db_class.students.extend(students)
    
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
    if current_user.role == UserRole.admin:
        return db.query(models.Class).all()
    
    if current_user.role == UserRole.teacher:
        return current_user.teaching_classes

    if current_user.role == UserRole.student:
        return current_user.enrolled_classes
        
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
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()

    if not db_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")

    if current_user.role == UserRole.admin:
        return db_class

    if current_user.role == UserRole.teacher and db_class in current_user.teaching_classes:
        return db_class

    if current_user.role == UserRole.student and db_class in current_user.enrolled_classes:
        return db_class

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

    if teacher not in db_class.teachers:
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
    - Admins can enroll any student.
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
    
    if student not in db_class.students:
        db_class.students.append(student)
        db.commit()
        db.refresh(db_class)

    return db_class

# === ROUTES MOVED FROM assignment_router.py ===

@router.get("/{class_id}/assignments", response_model=List[assignment_schema.AssignmentOut])
def get_assignments_for_class(
    class_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Get all assignments for a specific class.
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
            detail="You do not have permission to view assignments for this class."
        )

    return db_class.assignments


@router.post("/{class_id}/assignments", response_model=assignment_schema.AssignmentOut, status_code=status.HTTP_201_CREATED)
def create_assignment_for_class(
    class_id: int,
    assignment: assignment_schema.AssignmentCreate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Create a new assignment for a specific class.
    - Admins or teachers of the class can create assignments.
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


@router.put("/{class_id}/assignments/{assignment_id}", response_model=assignment_schema.AssignmentOut)
def update_assignment_for_class(
    class_id: int,
    assignment_id: int,
    assignment_update: assignment_schema.AssignmentUpdate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Update an assignment for a specific class.
    - Admins or teachers of the class can update assignments.
    """
    # Check if class exists
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Class not found"
        )

    # Check if assignment exists and belongs to the class
    db_assignment = db.query(models.Assignment).filter(
        models.Assignment.id == assignment_id,
        models.Assignment.class_id == class_id
    ).first()
    if not db_assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found"
        )

    # Check permissions
    if current_user.role != UserRole.admin and current_user not in db_class.teachers:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update assignments for this class."
        )

    # Update assignment with provided data
    update_data = assignment_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_assignment, field, value)

    db.commit()
    db.refresh(db_assignment)
    return db_assignment


@router.delete("/{class_id}/assignments/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_assignment_for_class(
    class_id: int,
    assignment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Delete an assignment for a specific class.
    - Admins or teachers of the class can delete assignments.
    """
    # Check if class exists
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Class not found"
        )

    # Check if assignment exists and belongs to the class
    db_assignment = db.query(models.Assignment).filter(
        models.Assignment.id == assignment_id,
        models.Assignment.class_id == class_id
    ).first()
    if not db_assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found"
        )

    # Check permissions
    if current_user.role != UserRole.admin and current_user not in db_class.teachers:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete assignments for this class."
        )

    # Delete related submissions first
    from app.models.submission_model import Submission
    db.query(Submission).filter(Submission.assignment_id == assignment_id).delete()
    
    # Then delete the assignment
    db.delete(db_assignment)
    db.commit()
    return None


@router.put("/{class_id}", response_model=class_schema.ClassOut)
def update_class(
    class_id: int,
    class_update: class_schema.ClassUpdate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Update class information.
    - Admins can update any class.
    - Teachers can only update classes they teach.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=404, detail="Class not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and db_class in current_user.teaching_classes)

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this class."
        )

    update_data = class_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_class, field, value)

    db.commit()
    db.refresh(db_class)
    return db_class

@router.delete("/{class_id}/students/{student_id}", response_model=class_schema.ClassOut)
def remove_student_from_class(
    class_id: int,
    student_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Remove a student from a class.
    - Admins can remove any student.
    - Teachers can only remove students from classes they teach.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=404, detail="Class not found")

    student = db.query(models.User).filter(models.User.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    is_admin = current_user.role == UserRole.admin
    is_teacher_of_class = (current_user.role == UserRole.teacher and db_class in current_user.teaching_classes)

    if not (is_admin or is_teacher_of_class):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to remove students from this class."
        )

    if student in db_class.students:
        db_class.students.remove(student)
        db.commit()
        db.refresh(db_class)

    return db_class

@router.delete("/{class_id}/teachers/{teacher_id}", response_model=class_schema.ClassOut)
def remove_teacher_from_class(
    class_id: int,
    teacher_id: int,
    db: Session = Depends(database.get_db),
    current_admin: models.User = Depends(dependencies.get_current_admin_user)
):
    """
    Remove a teacher from a class. Only accessible by an admin.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=404, detail="Class not found")

    teacher = db.query(models.User).filter(models.User.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher not found")

    if teacher in db_class.teachers:
        db_class.teachers.remove(teacher)
        db.commit()
        db.refresh(db_class)

    return db_class

@router.delete("/{class_id}")
def delete_class(
    class_id: int,
    db: Session = Depends(database.get_db),
    current_admin: models.User = Depends(dependencies.get_current_admin_user)
):
    """
    Delete a class. Only accessible by an admin.
    """
    db_class = db.query(models.Class).filter(models.Class.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=404, detail="Class not found")
    
    db.delete(db_class)
    db.commit()
    
    return {"message": "Class deleted successfully"}