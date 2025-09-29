from fastapi import FastAPI
from .routers import auth_router, class_router, assignment_router, submission_router

app = FastAPI()

app.include_router(auth_router.router)
app.include_router(class_router.router)
app.include_router(assignment_router.router)
app.include_router(submission_router.router) 

@app.get("/")
def read_root():
    return {"message": "Student Portal API is running!"}