from fastapi import APIRouter, Depends, HTTPException

from app.models import User
from app.schemas.kanji import OriginIndexOut, WordOriginOut
from app.security import current_user
from app.services import origins as service
from app.services.language import get_lang

router = APIRouter(prefix="/api/origins", tags=["kanji"])


@router.get("/words", response_model=OriginIndexOut)
def word_index(user: User = Depends(current_user)):
    return service.index()


@router.get("/words/{slug}", response_model=WordOriginOut)
def word_origin(slug: str, user: User = Depends(current_user), lang: str = Depends(get_lang)):
    found = service.word_origin(slug, lang)
    if found is None:
        raise HTTPException(status_code=404, detail="No origin written for this word")
    return found
