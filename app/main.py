from fastapi import FastAPI

from app.routes.ask import router as ask_router
from app.routes.health import router as health_router


app = FastAPI(
    title="Acculevel Inspection RAG API",
    description="Query inspection data with hybrid retrieval and grounded Gemini answers.",
    version="1.0.0",
)

app.include_router(health_router)
app.include_router(ask_router)