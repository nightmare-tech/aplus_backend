# A+ Academy Backend API

A comprehensive educational platform backend built with FastAPI, SQLAlchemy, and PostgreSQL.

## Features

- **User Management**: Complete user system with roles (admin, teacher, student)
- **Class Management**: Create and manage classes with teacher and student assignments
- **Assignment System**: Create, manage, and track assignments
- **Announcement System**: Post and manage class announcements
- **Authentication**: JWT-based authentication with role-based access control
- **Database**: PostgreSQL with Alembic migrations

## Tech Stack

- **Framework**: FastAPI
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Authentication**: JWT tokens with bcrypt password hashing
- **Migrations**: Alembic
- **Validation**: Pydantic schemas
- **Documentation**: Automatic OpenAPI/Swagger docs

## Getting Started

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up environment variables:
```bash
export DATABASE_URL="postgresql://username:password@localhost/aplus_academy"
export JWT_SECRET_KEY="your-secret-key"
export JWT_ALGORITHM="HS256"
export ACCESS_TOKEN_EXPIRE_MINUTES=30
```

3. Run database migrations:
```bash
alembic upgrade head
```

4. Start the development server:
```bash
uvicorn app.main:app --reload
```

5. Access the API documentation at [http://localhost:8000/docs](http://localhost:8000/docs)

## API Endpoints

### Authentication
- `POST /auth/token` - Login and get access token
- `POST /auth/users/` - Create new user (admin only)
- `GET /auth/users/` - Get all users (admin only)
- `PUT /auth/users/{user_id}` - Update user (admin only)
- `DELETE /auth/users/{user_id}` - Delete user (admin only)

### Classes
- `GET /classes/` - Get classes (role-based)
- `POST /classes/` - Create class (admin only)
- `GET /classes/{class_id}` - Get class details
- `PUT /classes/{class_id}` - Update class (admin/teacher)
- `POST /classes/{class_id}/teachers/{teacher_id}` - Assign teacher (admin only)
- `POST /classes/{class_id}/students/{student_id}` - Enroll student
- `DELETE /classes/{class_id}/students/{student_id}` - Remove student
- `DELETE /classes/{class_id}/teachers/{teacher_id}` - Remove teacher (admin only)

### Assignments
- `GET /classes/{class_id}/assignments` - Get class assignments
- `POST /classes/{class_id}/assignments` - Create assignment (admin/teacher)

### Announcements
- `GET /announcements/class/{class_id}` - Get class announcements
- `POST /announcements/class/{class_id}` - Create announcement (admin/teacher)
- `PUT /announcements/{announcement_id}` - Update announcement
- `DELETE /announcements/{announcement_id}` - Delete announcement

## Database Models

### User
- id, email, first_name, last_name
- role (admin/teacher/student)
- student_id (for students)
- phone_number
- hashed_password

### Class
- id, name, description
- teachers (many-to-many with User)
- students (many-to-many with User)

### Assignment
- id, title, description, due_date
- class_id, author_id
- created_at

### Announcement
- id, title, content
- class_id, author_id
- created_at, updated_at

## Role-Based Access Control

### Admin
- Full access to all endpoints
- Can create, update, and delete users
- Can create, update, and delete classes
- Can assign teachers and enroll students

### Teacher
- Can view assigned classes
- Can create assignments and announcements for their classes
- Can enroll students in their classes
- Can update class information for their classes

### Student
- Can view enrolled classes
- Can view assignments and announcements for their classes
- Cannot create or modify content

## Database Migrations

The project uses Alembic for database migrations:

```bash
# Create a new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback migrations
alembic downgrade -1
```

## Development

To contribute to this project:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Run migrations if database changes
6. Submit a pull request

## Testing

Run tests with:
```bash
pytest
```

## License

This project is licensed under the MIT License.
