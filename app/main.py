from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os
from .routers import auth_router, class_router, assignment_router, submission_router, announcement_router, study_material_router, watermark_router, upload_router, google_auth_router, google_drive_router

# Load environment variables from .env file
load_dotenv(dotenv_path=".env")

app = FastAPI()

origins = [
    "http://localhost:3000", # Next.js default port
    "http://localhost:5173", # Vite default port
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:8000", # Backend localhost
    "http://localhost:8000", # Backend localhost
    # Production domains - replace with your actual domain
    "https://yourdomain.com",
    "https://www.yourdomain.com",
    "https://app.yourdomain.com", # if using app subdomain
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(class_router.router)
app.include_router(assignment_router.router)
app.include_router(submission_router.router)
app.include_router(announcement_router.router)
app.include_router(study_material_router.router)
app.include_router(watermark_router.router)
app.include_router(upload_router.router)
app.include_router(google_auth_router.router)
app.include_router(google_drive_router.router) 

@app.get("/")
def read_root():
    return {"message": "Student Portal API is running!"}