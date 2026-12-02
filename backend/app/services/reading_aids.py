"""Lire mieux: furigana that fade, guesses before a story, its quiz and the mystery of the day.
Rules and reasons: docs/superpowers/specs/2026-12-02-lire-mieux-design.md."""
import hashlib
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Card, Item, Story, StoryAnswer, User
from app.schemas.learning import MysteryOut, PretestQuestion, QuizOut, StoryAnswersOut
from app.services import events, srs
from app.services.language import EN, pick

PALE_DAYS = 7  # a reading card in review this stable: its furigana pale
PRETEST_SIZE = 2
PRETEST_PHASES = ("pre", "skip")  # a pre-test answered or skipped is never asked again for that story
REVIEW_STATE = 2  # fsrs.State.Review


def _on(user: User, flag: str) -> bool:
    return events.flags_of(user)[flag]


def _linked(story: Story) -> list[str]:
    """Slugs of the words carried by a segment, once each, in text order."""
    seen: list[str] = []
    for seg in story.segments or []:
        slug = seg.get("s") if isinstance(seg, dict) else None
        if slug and slug not in seen:
            seen.append(slug)
    return seen


# ---------------------------------------------------------------- furigana fade


def fade_level(card: Card) -> str | None:
    """'gone' for a solid reading card, 'pale' for one in review at 7 days or more, else None."""
    if srs.is_solid(card):
        return "gone"
    if card.state == REVIEW_STATE and card.stability is not None and card.stability >= PALE_DAYS:
        return "pale"
    return None


def fade(db: Session, user: User, story: Story) -> dict[str, str]:
    """Only the reading card counts: knowing a word's meaning is not knowing how its kanji are read."""
    if not _on(user, "furigana_fade"):
        return {}
    linked = _linked(story)
    if not linked:
        return {}
    rows = db.execute(
        select(Item.slug, Card)
        .join(Card, Card.item_id == Item.id)
        .where(Card.user_id == user.id, Card.kind == srs.READING, Item.slug.in_(linked))
    ).all()
    out = {}
    for slug, card in rows:
        level = fade_level(card)
        if level:
            out[slug] = level
    return out


# ---------------------------------------------------------------- pre-test


def _hash(story_slug: str, word_slug: str) -> int:
    return int(hashlib.sha256(f"{story_slug}:{word_slug}".encode()).hexdigest(), 16)


def _meaning(item: Item, lang: str) -> str:
    return pick(item.meaning_fr, item.meaning_en, lang)


def pretest_question(db: Session, story: Story, item: Item, lang: str) -> PretestQuestion | None:
    """The right meaning and two others of the same part of speech from outside the story. The same
    story and word always give the same choices, in the same places, so the server can judge."""
    h = _hash(story.slug, item.slug)
    right = _meaning(item, lang)
    taken = set(_linked(story)) | set(story.word_slugs or [])
    pool: list[str] = []
    for other in db.scalars(select(Item).where(Item.pos == item.pos, Item.kind == "word").order_by(Item.freq_rank, Item.id)):
        text = _meaning(other, lang)
        if other.slug in taken or not text or text == right or text in pool:
            continue
        pool.append(text)
    if len(pool) < 2:
        return None
    first = h % len(pool)
    second = (first + 1 + (h // 7) % (len(pool) - 1)) % len(pool)
    choices = [pool[first], pool[second]]
    answer = h % 3
    choices.insert(answer, right)
    return PretestQuestion(word=item.slug, jp=item.jp, reading=item.reading, choices=choices, answer=answer)


def _story_items(db: Session, story: Story) -> dict[str, Item]:
    slugs = story.word_slugs or []
    return {i.slug: i for i in db.scalars(select(Item).where(Item.slug.in_(slugs)))} if slugs else {}


def pretest_done(db: Session, user: User, story: Story) -> bool:
    """True once this learner answered or skipped the pre-test of this story."""
    return db.scalar(
        select(StoryAnswer.id)
        .where(StoryAnswer.user_id == user.id, StoryAnswer.story_id == story.id,
               StoryAnswer.phase.in_(PRETEST_PHASES))
        .limit(1)
    ) is not None


def pretest(db: Session, user: User, story: Story, lang: str) -> list[PretestQuestion]:
    """Up to two of the story's words the learner has never met (no card at all), in text order,
    once per story: answered or skipped, it is not asked again."""
    if not _on(user, "story_quiz") or pretest_done(db, user, story):
        return []
    items = _story_items(db, story)
    if not items:
        return []
    met = set(db.scalars(select(Card.item_id).where(Card.user_id == user.id, Card.item_id.in_([i.id for i in items.values()]))))
    order = {slug: n for n, slug in enumerate(_linked(story))}
    unmet = sorted((i for i in items.values() if i.id not in met), key=lambda i: order.get(i.slug, len(order)))
    out = []
    for item in unmet:
        q = pretest_question(db, story, item, lang)
        if q is not None:
            out.append(q)
        if len(out) == PRETEST_SIZE:
            break
    return out


# ---------------------------------------------------------------- quiz and mystery


def quiz(user: User, story: Story, lang: str) -> list[QuizOut] | None:
    if not story.quiz or not _on(user, "story_quiz"):
        return None
    en = lang == EN
    return [
        QuizOut(
            kind=q["kind"],
            q=q["q_en"] if en else q["q_fr"],
            choices=q["choices_en"] if en else q["choices_fr"],
            answer=q["answer"],
            seg=q["seg"],
        )
        for q in story.quiz
    ]


def mystery(user: User, story: Story, lang: str) -> MysteryOut | None:
    m = story.mystery
    if not m or not _on(user, "mystery"):
        return None
    en = lang == EN
    return MysteryOut(q=m["q_en"] if en else m["q_fr"], a=m["a_en"] if en else m["a_fr"], seg=m["seg"])


def mystery_question(user: User, story: Story, lang: str) -> str | None:
    m = mystery(user, story, lang)
    return m.q if m else None


# ---------------------------------------------------------------- answers


class BadAnswer(ValueError):
    """An answer that does not match a question of the story."""


class AlreadyDone(ValueError):
    """The pre-test of this story was already answered or skipped."""


def record_answers(db: Session, user: User, story: Story, phase: str, answers: list, now: datetime) -> StoryAnswersOut:
    """Judges every answer before writing any: one bad answer and nothing is saved.
    `skip` records a pre-test passed without answers (one row, ref "-", choice -1)."""
    results: list[bool] = []
    if phase in PRETEST_PHASES and pretest_done(db, user, story):
        raise AlreadyDone("the pre-test of this story is already done")
    if phase == "skip":
        if answers:
            raise BadAnswer("a skipped pre-test has no answers")
        db.add(StoryAnswer(user_id=user.id, story_id=story.id, phase="skip", ref="-", choice=-1, correct=False,
                           created_at=now))
        db.commit()
        return StoryAnswersOut(results=[], right=0, total=0)
    if not answers:
        raise BadAnswer("no answer")
    if phase == "post":
        questions = story.quiz or []
        if not questions:
            raise BadAnswer("this story has no quiz")
        for a in answers:
            if not a.ref.isdigit() or int(a.ref) >= len(questions):
                raise BadAnswer(f"unknown question {a.ref!r}")
            results.append(questions[int(a.ref)]["answer"] == a.choice)
    else:
        items = _story_items(db, story)
        for a in answers:
            if a.ref not in items:
                raise BadAnswer(f"unknown word {a.ref!r}")
            # The right choice's place depends only on the story and the word (see pretest_question).
            results.append(_hash(story.slug, a.ref) % 3 == a.choice)
    db.add_all(
        StoryAnswer(user_id=user.id, story_id=story.id, phase=phase, ref=a.ref, choice=a.choice, correct=ok,
                    created_at=now)
        for a, ok in zip(answers, results)
    )
    right = sum(results)
    events.add_event(db, user, "quiz_done" if phase == "post" else "pretest_done", now, feature="story_quiz",
                     props={"right": right, "total": len(results)})
    db.commit()
    return StoryAnswersOut(results=results, right=right, total=len(results))
