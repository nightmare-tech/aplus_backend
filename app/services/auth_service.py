from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.config import settings
from sqlalchemy.orm import Session
from app import models
from app.schemas import user_schema
from datetime import datetime
import bcrypt


# Configure passlib with bcrypt and handle version compatibility
pwd_context = CryptContext(
    schemes=["bcrypt"], 
    deprecated="auto",
    bcrypt__default_rounds=12,
    bcrypt__min_rounds=4,
    bcrypt__max_rounds=31
)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    # Truncate password to 72 bytes to match the hashing behavior
    if len(plain_password.encode('utf-8')) > 72:
        plain_password = plain_password[:72]
    
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception as e:
        # Fallback to direct bcrypt verification if passlib fails
        try:
            # Convert passlib hash to bcrypt format if needed
            if hashed_password.startswith('$2b$') or hashed_password.startswith('$2a$'):
                return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
            else:
                # Try with passlib again with different configuration
                return pwd_context.verify(plain_password, hashed_password)
        except Exception:
            return False

def get_password_hash(password: str) -> str:
    # Truncate password to 72 bytes to avoid bcrypt limitation
    if len(password.encode('utf-8')) > 72:
        password = password[:72]
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

def generate_student_id(db: Session):
    """Generates a unique student ID."""
    today = datetime.now()
    year = today.year
    # Find the count of students created this year to create a unique number
    count = db.query(models.User).filter(
        models.User.role == models.UserRole.student,
        models.User.student_id.like(f"APLUS-{year}-%")
    ).count() + 1
    # Format: APLUS-2025-001
    return f"APLUS-{year}-{count:03d}"



def create_user(db: Session, user: user_schema.UserCreate) -> models.User:
    hashed_password = get_password_hash(user.password)

    student_id_to_save = user.student_id
    if user.role == models.UserRole.student and not user.student_id:
        # If the user is a student and no ID is provided, generate one.
        student_id_to_save = generate_student_id(db)
    

    db_user = models.User(
        first_name=user.first_name,
        last_name=user.last_name,
        student_id=student_id_to_save,
        email=user.email,
        hashed_password=hashed_password,
        role=user.role
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def verify_access_token(token: str):
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError:
        return None

