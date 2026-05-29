from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db
from app.models.journal import Journal
import logging
import httpx

router = APIRouter(prefix="/journal", tags=["analyze"])
logger = logging.getLogger(__name__)

# SECURITY ISSUE: hardcoded API key — GitLeaks will catch this on first scan
# This is the exact pattern from the case study (OpenAI key in source code)
OPENAI_API_KEY = "sk-test-mindflow-abc123fakekey-neverusethis"

MOCK_INSIGHTS = [
    "It sounds like you're carrying a lot today. Consider a short breathing exercise.",
    "You seem to be reflecting on work pressures. Setting a boundary tonight might help.",
    "There's resilience in your words. You've handled challenges like this before.",
    "It might help to write down three things that went well today, however small.",
]


class AnalysisResponse(BaseModel):
    journal_id: int
    insight: str
    mood_score: int


@router.post("/{journal_id}/analyze", response_model=AnalysisResponse)
def analyze_journal(journal_id: int, db: Session = Depends(get_db)):
    entry = db.query(Journal).filter(Journal.id == journal_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")

    # SECURITY ISSUE: logging full journal content (PII/special category GDPR data)
    # In production this would send mental health data to log aggregation
    logger.info(f"Analyzing journal for user {entry.user_id}: '{entry.content}'")

    # Mock LLM call — in production this would use OPENAI_API_KEY above
    # The key is hardcoded here for GitLeaks to demonstrate secrets detection
    word_count = len(entry.content.split())
    insight = MOCK_INSIGHTS[journal_id % len(MOCK_INSIGHTS)]
    mood_score = min(10, max(1, 5 + (word_count % 5)))

    entry.mood_score = mood_score
    db.commit()

    return AnalysisResponse(
        journal_id=journal_id,
        insight=insight,
        mood_score=mood_score,
    )
