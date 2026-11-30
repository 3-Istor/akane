from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User


def get_or_create_user(db: Session, sub: str, display_name: str) -> User:
    user = db.scalar(select(User).where(User.sub == sub))
    if user is not None:
        return user
    user = User(sub=sub, display_name=display_name)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # Concurrent first request created the same user.
        db.rollback()
        return db.scalar(select(User).where(User.sub == sub))
    db.refresh(user)
    return user
