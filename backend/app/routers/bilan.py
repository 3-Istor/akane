"""Mon bilan: the learner's own data only. There is no user parameter: every view is the caller's."""
import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.bilan import BilanOut, JournalOut, WordDetailOut, WordPage, WordRow
from app.security import current_user
from app.services import bilan as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/bilan", tags=["bilan"])


@router.get("", response_model=BilanOut)
def get_bilan(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now),
              lang: str = Depends(get_lang)):
    return service.bilan(db, user, now, lang)


@router.get("/words", response_model=list[WordRow])
def get_words(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now),
              lang: str = Depends(get_lang)):
    return service.words(db, user, now, lang)


@router.get("/wordlist", response_model=WordPage)
def get_word_page(
    filter: str = Query("all", pattern="^(" + "|".join(service.WORD_FILTERS) + ")$"),
    offset: int = Query(0, ge=0),
    limit: int = Query(service.WORDS_PAGE, ge=1, le=service.WORDS_PAGE_MAX),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """One page of the words, most trouble first, with the count of each filter."""
    return service.words_page(db, user, now, lang, filter, offset, limit)


@router.get("/words/{slug}", response_model=WordDetailOut)
def get_word(slug: str, user: User = Depends(current_user), db: Session = Depends(get_db),
             now: datetime = Depends(get_now), lang: str = Depends(get_lang)):
    try:
        return service.word(db, user, slug, now, lang)
    except service.UnknownWord:
        raise HTTPException(status_code=404, detail="Word not found")


@router.get("/journal", response_model=JournalOut)
def get_journal(
    before: int | None = Query(None, ge=1),
    limit: int = Query(service.JOURNAL_LIMIT, ge=1, le=service.JOURNAL_MAX),
    item: str | None = Query(None, min_length=1, max_length=255),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(get_lang),
):
    return service.journal(db, user, before, limit, item, lang)


@router.get("/export")
def get_export(download: bool = False, user: User = Depends(current_user), db: Session = Depends(get_db),
               now: datetime = Depends(get_now), lang: str = Depends(get_lang)):
    """A compact JSON of the learner's own learning, for an AI to read (or a file with download=1)."""
    body = json.dumps(jsonable_encoder(service.export(db, user, now, lang)), ensure_ascii=False,
                      separators=(",", ":"))
    headers = {"Cache-Control": "no-store"}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="akane-bilan-{now.date().isoformat()}.json"'
    return Response(content=body, media_type="application/json", headers=headers)
