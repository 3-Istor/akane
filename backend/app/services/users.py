from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.schemas.learning import MeOut
from app.services import events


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


def delete_user(db: Session, user_id: int) -> bool:
    """Delete a user and every row they own, in every table, in one transaction (an admin
    removing an unused duplicate account).

    Every column that points at users.id is read from the models' metadata, so a table added later is covered.
    Rows of other people that only make sense with the user's rows go too (votes on their ideas, reactions to their
    activity); `messages.deleted_by` (an admin who deleted someone else's message) is emptied. False when unknown."""
    from sqlalchemy import delete, or_, update

    from app.database import Base
    from app.models import Achievement, DayLog, Idea, IdeaVote, Message, Reaction, StoryRead

    if db.get(User, user_id) is None:
        return False
    # One transaction: everything goes, or nothing does.
    try:
        owned = Achievement.user_id == user_id
        targets = [f"achievement:{i}" for i in db.scalars(select(Achievement.id).where(owned))]
        targets += [f"story:{i}" for i in db.scalars(select(StoryRead.id).where(StoryRead.user_id == user_id))]
        targets += [f"session:{i}" for i in db.scalars(select(DayLog.id).where(DayLog.user_id == user_id))]
        if targets:
            db.execute(delete(Reaction).where(Reaction.target.in_(targets)))
        db.execute(delete(IdeaVote).where(IdeaVote.idea_id.in_(select(Idea.id).where(Idea.user_id == user_id))))
        db.execute(update(Message).where(Message.deleted_by == user_id, Message.user_id != user_id)
                   .values(deleted_by=None))
        # Children first (review_logs before cards, jlpt_responses before jlpt_attempts...).
        for table in reversed(Base.metadata.sorted_tables):
            if table.name == User.__tablename__:
                continue
            columns = [c for c in table.columns
                       if any(fk.column.table.name == User.__tablename__ for fk in c.foreign_keys)]
            if columns:
                db.execute(delete(table).where(or_(*(c == user_id for c in columns))))
        db.execute(delete(User.__table__).where(User.__table__.c.id == user_id))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return True


def me_out(user: User, db: Session | None = None) -> MeOut:
    """GET /api/me, and the `me` of GET /api/home. With `db`, the débutants' fields that read the database (the
    offer's history and the kana read); without, they keep their defaults."""
    from app.services import kana_path, news  # here: news reads app.services.language, which imports this module

    path = kana_path.on_path(user)
    return MeOut(
        kana_level=kana_path.effective_level(user),
        kana_path=path,
        needs_onboarding=kana_path.needs_onboarding(user),
        level_offer=kana_path.offer_eligible(db, user) if db is not None else False,
        hiragana_done=(not path) or (db is not None and kana_path.hiragana_done(kana_path.known(db, user))),
        display_name=user.display_name,
        new_per_day=user.new_per_day,
        reading_per_day=user.reading_per_day,
        placement_done=user.placement_done,
        language=user.language,
        is_admin=events.is_admin(user),
        ai_plan=bool(user.ai_plan),
        flags=events.flags_of(user),
        sound_effects=user.sound_effects is not False,
        session_due_cap=user.session_due_cap if user.session_due_cap is not None else 60,
        writing_minutes=user.writing_minutes if user.writing_minutes is not None else 15,
        news_unseen=news.unseen_count(user),
    )
