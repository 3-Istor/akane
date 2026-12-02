from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.kanji import KanjiListOut, KanjiOut
from app.security import current_user
from app.services import kanji as service
from app.services.language import get_lang

router = APIRouter(prefix="/api/kanji", tags=["kanji"])


@router.get("", response_model=KanjiListOut)
def list_kanji(user: User = Depends(current_user), db: Session = Depends(get_db), lang: str = Depends(get_lang)):
    return service.list_kanji(db, user, lang)


@router.get("/{char}", response_model=KanjiOut)
def get_kanji(
    char: str, user: User = Depends(current_user), db: Session = Depends(get_db), lang: str = Depends(get_lang)
):
    found = service.get_kanji(db, user, char, lang)
    if found is None:
        raise HTTPException(status_code=404, detail="This kanji is not in Akane's words")
    return found
