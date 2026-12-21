from fastapi import FastAPI
from app.routes.auth_routes import router as auth_router
from app.routes.resume_routes import router as resume_router
from app.routes.profile_routes import router as profile_router
from app.routes.skill_routes import router as skill_router
from app.routes.search_routes import router as search_router
from app.routes.resume_download_routes import router as resume_download_router
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="ResumeMatch",
    description="AI-powered Resume Search and Candidate Matching System",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(resume_router)
app.include_router(profile_router)
app.include_router(skill_router)
app.include_router(search_router)
app.include_router(resume_download_router)


@app.get("/")
def home():

    return {
        "message": "Welcome to ResumeMatch API"
    }
