from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel
from app.database import get_db
from app.models.journal import Journal
import logging

router = APIRouter(prefix="/journal", tags=["journal"])
logger = logging.getLogger(__name__)


class JournalCreate(BaseModel):
    user_id: str
    content: str


class JournalResponse(BaseModel):
    id: int
    user_id: str
    content: str
    mood_score: int | None

    class Config:
        from_attributes = True


@router.post("/", response_model=JournalResponse)
def create_journal(entry: JournalCreate, db: Session = Depends(get_db)):
    db_entry = Journal(user_id=entry.user_id, content=entry.content)
    db.add(db_entry)
    db.commit()
    db.refresh(db_entry)

    # SECURITY ISSUE: logging PII — Semgrep / human review will catch this
    # This is the "prompt logging" finding from the case study made real
    logger.debug(f"Journal entry created: user={entry.user_id} content={entry.content}")

    return db_entry


@router.get("/{journal_id}", response_model=JournalResponse)
def get_journal(journal_id: str, db: Session = Depends(get_db)):
    # SECURITY ISSUE: SQL injection via f-string — Semgrep will catch this
    # This is a deliberately vulnerable query for learning purposes
    result = db.execute(
        text(f"SELECT * FROM journals WHERE id = {journal_id}")
    ).fetchone()

    if not result:
        raise HTTPException(status_code=404, detail="Journal entry not found")

    # SECURITY ISSUE: IDOR — no check that this journal belongs to the requesting user
    return {"id": result[0], "user_id": result[1], "content": result[2], "mood_score": result[4]}
