import logging
from fastapi import FastAPI
from app.routers import journal, analyze
from app.database import init_db

logging.basicConfig(level=logging.DEBUG, format="%(levelname)s %(name)s:%(filename)s:%(lineno)d %(message)s")

app = FastAPI(
    title="MindFlow API",
    description="AI-powered mental wellness journaling — DevSecOps learning project",
    version="0.1.0",
)

@app.on_event("startup")
def startup():
    init_db()

app.include_router(journal.router)
app.include_router(analyze.router)

@app.get("/health")
def health():
    return {"status": "ok", "service": "mindflow-api"}
