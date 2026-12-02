"""The learner's avatar and public name."""
from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Profile, User
from app.schemas.profile import CatalogOut, ProfileIn, ProfileOut
from app.services import achievements, cosmetics, language

# ProfileIn field -> cosmetics kind
FIELDS = {"character": "character", "bandana": "bandana", "accessory": "accessory", "background": "background"}


class CosmeticRefused(Exception):
    """An unknown or locked cosmetic id."""


class ProfileConflict(Exception):
    """Concurrent writes kept the profile from being saved."""


def _catalog(unlocked: set[str], lang: str = "fr") -> CatalogOut:
    def items(kind: str) -> list[dict]:
        return [
            {
                **{k: v for k, v in c.items() if k not in ("unlock", "label_en")},
                "label_fr": cosmetics.label(c, lang),
                "unlocked": cosmetics.is_unlocked(c, unlocked),
                "unlock_title_fr": achievements.title_of(c["unlock"], lang) if c["unlock"] else None,
            }
            for c in cosmetics.KINDS[kind]
        ]

    return CatalogOut(
        characters=items("character"),
        bandanas=items("bandana"),
        accessories=items("accessory"),
        backgrounds=items("background"),
    )


def get_profile(db: Session, user: User, lang: str = "fr") -> ProfileOut:
    p = db.get(Profile, user.id)
    chosen = {f: getattr(p, f) for f in FIELDS} if p else dict(cosmetics.DEFAULTS)
    return ProfileOut(
        nickname=p.nickname if p else None,
        display_name=user.display_name,
        language=user.language,
        catalog=_catalog(achievements.unlocked_keys(db, user), lang),
        **chosen,
    )


def _check(body: ProfileIn, unlocked: set[str]) -> None:
    for field, kind in FIELDS.items():
        value = getattr(body, field)
        if value is None and kind == "accessory":
            continue
        entry = cosmetics.find(kind, value) if value is not None else None
        if entry is None:
            raise CosmeticRefused(f"Unknown {kind}: {value}")
        if not cosmetics.is_unlocked(entry, unlocked):
            raise CosmeticRefused(f"Locked {kind}: {value}")


def save_profile(
    db: Session, user: User, body: ProfileIn, now: datetime, accept_language: str | None = None
) -> ProfileOut:
    """Raises CosmeticRefused before anything is written, ProfileConflict when
    concurrent writes kept it from being saved. The answer is in the language
    the profile has once saved (the request's Accept-Language when it follows
    the device)."""
    _check(body, achievements.unlocked_keys(db, user))
    for _ in range(2):
        p = db.get(Profile, user.id)
        if p is None:
            p = Profile(user_id=user.id)
            db.add(p)
        for field in FIELDS:
            setattr(p, field, getattr(body, field))
        if "nickname" in body.model_fields_set:
            p.nickname = body.nickname
        if "language" in body.model_fields_set:
            user.language = body.language
        p.updated_at = now
        try:
            db.commit()
            return get_profile(db, user, language.resolve(user.language, accept_language))
        except IntegrityError:
            db.rollback()  # a concurrent request created the row: update it instead
    raise ProfileConflict(user.id)
