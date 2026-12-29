
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.bugs import router as bugs_router
from app.api.analytics import router as analytics_router
from app.api.knowledge_base import router as knowledge_base_router
from app.api.async_bugs import router as async_bugs_router


app = FastAPI(
    title="Intelligent Bug Diagnosis Platform",
    description="AI-powered software bug analysis and fix recommendation assistance.",
    version="0.1.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "message": "Intelligent Bug Diagnosis Platform API is running",
        "status": "success",
        "version": "0.1.0",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


app.include_router(bugs_router)
app.include_router(analytics_router)
app.include_router(knowledge_base_router)
app.include_router(async_bugs_router)
