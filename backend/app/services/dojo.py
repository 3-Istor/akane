"""The ear dojo: minimal pairs heard in several voices, and the learner's accuracy per contrast."""
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.content import dojo as content
from app.models import EarTrial, User
from app.schemas.dojo import ContrastProgress, DojoOut, ProgressOut, Score, TrialIn, WeekScore
from app.services import days
from app.services.events import flags_of
from app.services.language import pick

WEEKS = 6


def require_flag(user: User) -> None:
    if not flags_of(user).get("ear_dojo", True):
        raise HTTPException(status_code=403, detail="The ear dojo is switched off in the Labo")


def catalogue(lang: str) -> DojoOut:
    c = content.content()
    return DojoOut(
        contrasts=list(c.contrasts),
        words=[
            {"slug": w.slug, "jp": w.jp, "reading": w.reading, "meaning": pick(w.meaning_fr, w.meaning_en, lang),
             "accent": w.accent, "audio_slug": w.audio_slug}
            for w in c.words
        ],
        pairs=[{"id": p.id, "contrast": p.contrast, "words": p.words} for p in c.pairs],
    )


def record(db: Session, user: User, trials: list[TrialIn], now: datetime) -> None:
    """Store a round. The contrast and the verdict come from the content, never from the client."""
    pairs = {p.id: p for p in content.content().pairs}
    rows = []
    for n, t in enumerate(trials):
        pair = pairs.get(t.pair_id)
        if pair is None:
            raise HTTPException(status_code=422, detail=f"trial {n}: unknown pair {t.pair_id!r}")
        if t.target not in pair.words or t.answer not in pair.words:
            raise HTTPException(status_code=422, detail=f"trial {n}: words not in pair {t.pair_id!r}")
        rows.append(EarTrial(user_id=user.id, pair_id=pair.id, contrast=pair.contrast, kind=t.kind, voice=t.voice,
                             target=t.target, answer=t.answer, correct=t.target == t.answer, created_at=now))
    db.add_all(rows)
    db.commit()


def progress(db: Session, user: User, now: datetime) -> ProgressOut:
    monday, _ = days.week_bounds(days.today(now))
    first = monday - timedelta(weeks=WEEKS - 1)
    week_starts = [first + timedelta(weeks=i) for i in range(WEEKS)]
    weeks = {d: Score() for d in week_starts}
    per = {c: {"week": Score(), "last_week": Score(), "total": Score()} for c in content.CONTRASTS}

    totals = db.execute(
        select(EarTrial.contrast, func.count(), func.sum(case((EarTrial.correct, 1), else_=0)))
        .where(EarTrial.user_id == user.id)
        .group_by(EarTrial.contrast)
    ).all()
    for contrast, n, ok in totals:
        if contrast in per:
            per[contrast]["total"] = Score(trials=n, correct=int(ok or 0))

    # Only the recent weeks are read row by row; the day is the Paris day of the trial.
    since = datetime.combine(first, datetime.min.time(), tzinfo=days.PARIS) - timedelta(days=1)
    recent = db.execute(
        select(EarTrial.contrast, EarTrial.correct, EarTrial.created_at)
        .where(EarTrial.user_id == user.id, EarTrial.created_at >= since)
    ).all()
    last_monday = monday - timedelta(weeks=1)
    for contrast, correct, created in recent:
        if created.tzinfo is None:  # SQLite gives back naive UTC
            created = created.replace(tzinfo=timezone.utc)
        day = days.today(created)
        start, _ = days.week_bounds(day)
        if start in weeks:
            weeks[start].trials += 1
            weeks[start].correct += int(bool(correct))
        if contrast not in per:
            continue
        key = "week" if start == monday else "last_week" if start == last_monday else None
        if key:
            per[contrast][key].trials += 1
            per[contrast][key].correct += int(bool(correct))

    return ProgressOut(
        week_start=monday,
        contrasts=[ContrastProgress(contrast=c, **v) for c, v in per.items()],
        weeks=[WeekScore(week_start=d, **weeks[d].model_dump()) for d in week_starts],
    )
