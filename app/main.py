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
    # Production domains
    "https://aplussacademy.in",
    "https://www.aplussacademy.in",
    "https://aplusfrontend-kle49240n-nightmare-techs-projects.vercel.app", # Vercel URL
    "https://aplusfrontend-82hf5iu70-nightmare-techs-projects.vercel.app",
    "https://aplusfrontend-7nabemcsm-nightmare-techs-projects.vercel.app", # Latest Vercel URL
    "https://aplus-backend-production.up.railway.app", # Railway URL
    # Allow all Vercel preview URLs
    "https://*.vercel.app",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for now
    allow_credentials=False,  # Must be False when allow_origins is ["*"]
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