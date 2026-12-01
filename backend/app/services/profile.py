"""The learner's avatar and public name."""
from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Profile, User
from app.schemas.profile import CatalogOut, ProfileIn, ProfileOut
from app.services import achievements, cosmetics

# ProfileIn field -> cosmetics kind
FIELDS = {"character": "character", "bandana": "bandana", "accessory": "accessory", "background": "background"}


class CosmeticRefused(Exception):
    """An unknown or locked cosmetic id."""


class ProfileConflict(Exception):
    """Concurrent writes kept the profile from being saved."""


def _catalog(unlocked: set[str]) -> CatalogOut:
    def items(kind: str) -> list[dict]:
        return [
            {
                **{k: v for k, v in c.items() if k != "unlock"},
                "unlocked": cosmetics.is_unlocked(c, unlocked),
                "unlock_title_fr": achievements.title_of(c["unlock"]) if c["unlock"] else None,
            }
            for c in cosmetics.KINDS[kind]
        ]

    return CatalogOut(
        characters=items("character"),
        bandanas=items("bandana"),
        accessories=items("accessory"),
        backgrounds=items("background"),
    )


def get_profile(db: Session, user: User) -> ProfileOut:
    p = db.get(Profile, user.id)
    chosen = {f: getattr(p, f) for f in FIELDS} if p else dict(cosmetics.DEFAULTS)
    return ProfileOut(
        nickname=p.nickname if p else None,
        display_name=user.display_name,
        catalog=_catalog(achievements.unlocked_keys(db, user)),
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


def save_profile(db: Session, user: User, body: ProfileIn, now: datetime) -> ProfileOut:
    """Raises CosmeticRefused before anything is written, ProfileConflict when
    concurrent writes kept it from being saved."""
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
        p.updated_at = now
        try:
            db.commit()
            return get_profile(db, user)
        except IntegrityError:
            db.rollback()  # a concurrent request created the row: update it instead
    raise ProfileConflict(user.id)
