from fastapi import APIRouter
from src.api.v1 import (
    auth,
    business,
    system,
    questions,
    interviews,
    reports,
    learning,
    game,
    community,
    resumes,
    jobs,
    ai_interview,
    ai_voice,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(questions.router, prefix="/questions", tags=["questions"])
api_router.include_router(interviews.router, prefix="/interview-sessions", tags=["interview-sessions"])
api_router.include_router(ai_interview.router, prefix="/ai-interview", tags=["ai-interview"])
api_router.include_router(ai_voice.router, prefix="/ai-voice", tags=["ai-voice"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(learning.router, tags=["learning"])
api_router.include_router(game.router, prefix="/game", tags=["game"])
api_router.include_router(community.router, prefix="/community", tags=["community"])
api_router.include_router(resumes.router, prefix="/resumes", tags=["resumes"])
api_router.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
api_router.include_router(business.router, prefix="/business", tags=["business"])
api_router.include_router(system.router, prefix="/system", tags=["system"])
