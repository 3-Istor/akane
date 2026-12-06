"""Débutants: le chemin des kana (GET /api/kana, POST /api/kana/answers), the table of the kana, the kana the learner
reads (for the rōmaji crutch) and the kana check of the placement. Design:
docs/superpowers/specs/2026-12-06-debutants-design.md."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.content import kana as kc
from app.database import get_db
from app.models import User
from app.security import current_user
from app.services import kana_path as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/kana", tags=["kana"])


class AnswerIn(BaseModel):
    char: str = Field(min_length=1, max_length=8)
    mode: str = Field(pattern="^(sound|write)$")
    choice: str | None = Field(default=None, max_length=20)
    q: int | None = Field(default=None, ge=0, le=7)
    ok: bool | None = None
    shadow: bool = False


class CheckIn(BaseModel):
    read: list[str] = Field(default_factory=list, max_length=120)


def _path_only(user: User) -> None:
    if not service.on_path(user):
        raise HTTPException(status_code=409, detail="Le chemin des kana is for learners starting with the kana")


@router.get("")
def get_today(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now),
              lang: str = Depends(get_lang)):
    """The day's kana: due questions, then today's new lessons (created once a Paris day). 409 off the path."""
    _path_only(user)
    return service.today(db, user, now, lang)


@router.post("/answers")
def post_answer(body: AnswerIn, user: User = Depends(current_user), db: Session = Depends(get_db),
                now: datetime = Depends(get_now)):
    """One answer, judged here. 404 for a kana card the learner does not have, 422 for a sound without a choice."""
    _path_only(user)
    if body.mode == service.SOUND and body.choice is None:
        raise HTTPException(status_code=422, detail="A sound answer needs its choice")
    if body.mode == service.WRITE and body.ok is None:
        raise HTTPException(status_code=422, detail="A written answer needs ok")
    try:
        return service.answer(db, user, body.char, body.mode, now, choice=body.choice, q=body.q, ok=body.ok,
                              shadow=body.shadow)
    except service.UnknownKana:
        raise HTTPException(status_code=404, detail="Unknown kana card")


@router.get("/known")
def get_known(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The kana the learner reads, for the rōmaji crutch: empty and `path` false for a learner who reads kana."""
    if not service.on_path(user):
        return {"path": False, "read": [], "hiragana_done": True}
    read = service.known(db, user)
    return {"path": True, "read": sorted(read), "hiragana_done": service.hiragana_done(read)}


@router.get("/table")
def get_table(user: User = Depends(current_user), db: Session = Depends(get_db), lang: str = Depends(get_lang)):
    """Every lesson (with its tricks and notes) and the kana the learner reads: the table, open to everyone."""
    read = service.known(db, user)
    return {"lessons": [service.lesson_out(lesson, lang) for lesson in kc.content().lessons],
            "read": sorted(read), "path": service.on_path(user)}


@router.get("/check")
def get_check(user: User = Depends(current_user), lang: str = Depends(get_lang)):
    """The kana check of the placement: rows of hiragana with four sounds each. 409 off the path."""
    _path_only(user)
    return {"rows": service.check_rows(lang)}


@router.post("/check")
def post_check(body: CheckIn, user: User = Depends(current_user), db: Session = Depends(get_db),
               now: datetime = Depends(get_now)):
    """The kana the check found read: their sound card goes straight to review. 409 off the path."""
    _path_only(user)
    return {"added": service.save_check(db, user, body.read, now)}
