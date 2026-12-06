"""Débutants: the level a learner gave, the gentle offer to existing accounts, and le chemin des kana (the kana's own
FSRS cards, the day's lessons and reviews, the kana check of the placement, the words a beginner can already read).

Nothing here changes anything for a learner who reads kana: `on_path` is False for them, and every caller leaves
them as before. Design: docs/superpowers/specs/2026-12-06-debutants-design.md."""
from __future__ import annotations

import random
from datetime import datetime, timedelta

import fsrs
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.content import kana as kc
from app.content.schema import has_kanji
from app.models import Card, Item, KanaCard, ReviewLog, User
from app.services import days, srs
from app.services.language import FR, pick

LEVELS = ("zero", "hira", "kana", "kanji", "n5", "n4", "n3", "n2", "n1")
PATH_LEVELS = ("zero", "hira")
SOUND, WRITE = "sound", "write"
MODES = (SOUND, WRITE)
HIRA_PER_DAY = 15  # Brian's choice: up to 15 new kana a day while hiragana are being learned
KATA_PER_DAY = 5  # katakana after the hiragana, in small doses beside the words
WRITE_PER_DAY = 5  # handwriting cards of base kana already read, from the day after
NEW_WHEN_DUE_UNDER = 40  # no new kana while this many reviews wait
# The offer to existing accounts: shown when the learner has little history. Brian, with thousands of reviews, never.
OFFER_MAX_REVIEWS = 100
# users.level_offer of an account past the offer without answering it (backfilled by 0037 for accounts with that many
# reviews, Brian's among them; written at the first count that reaches it): never counted again.
OFFER_PAST = "past"
CHECK_KINDS = ("base", "dakuten", "handakuten")
REVIEW = int(fsrs.State.Review)


# ------------------------------------------------------------------ level and offer

def effective_level(user: User) -> str | None:
    """The level the learner gave; an account that went through the placement before levels existed reads kana."""
    if user.kana_level:
        return user.kana_level
    return "kana" if user.placement_done else None


def on_path(user: User) -> bool:
    """Le chemin des kana is for the learners who said they start from zero or read a few hiragana."""
    return effective_level(user) in PATH_LEVELS


def needs_onboarding(user: User) -> bool:
    """"Où en es-tu ?": asked once to an account that never finished the placement (a new one, or an existing one
    left at its start, as Brian's friend: whatever 0037 backfilled, the learner never chose), or to an account that
    accepted the offer, until the learner answers."""
    if user.level_set_at is not None:
        return False
    return user.level_offer == "accepted" or not user.placement_done


def offer_eligible(db: Session, user: User) -> bool:
    """The gentle offer "Tu veux indiquer ton vrai niveau ?": an existing account (placement done, level never chosen
    by the learner, offer neither accepted nor dismissed) with fewer than OFFER_MAX_REVIEWS reviews logged. Counted
    with a LIMIT, and only when the other conditions hold, so a learner past the offer never pays for it."""
    if user.level_set_at is not None or user.level_offer is not None or not user.placement_done:
        return False
    if user.kana_level not in (None, "kana"):
        return False
    sub = select(ReviewLog.id).where(ReviewLog.user_id == user.id).limit(OFFER_MAX_REVIEWS).subquery()
    if (db.scalar(select(func.count()).select_from(sub)) or 0) < OFFER_MAX_REVIEWS:
        return True
    # Past the offer for good (reviews are never removed): written once, so the count is never paid again.
    user.level_offer = OFFER_PAST
    db.commit()
    return False


class LevelRefused(Exception):
    pass


def set_level(db: Session, user: User, level: str, now: datetime) -> None:
    """The answer to "Où en es-tu ?". Refused once given (or never asked). "zero" skips the placement altogether."""
    if level not in LEVELS:
        raise ValueError(level)
    if not needs_onboarding(user):
        raise LevelRefused()
    user.kana_level = level
    user.level_set_at = now
    if level == "zero":
        user.placement_done = True
    db.commit()


def answer_offer(db: Session, user: User, action: str) -> None:
    """Idempotent: the same answer again (a retried request, a second device) changes nothing; the other one, or an
    answer to an offer never made, is refused."""
    if action not in ("accept", "dismiss"):
        raise ValueError(action)
    answered = "accepted" if action == "accept" else "dismissed"
    if user.level_offer == answered:
        return
    if not offer_eligible(db, user):
        raise LevelRefused()
    user.level_offer = answered
    db.commit()


# ------------------------------------------------------------------ what the learner reads

def _cards(db: Session, user: User, mode: str | None = None) -> list[KanaCard]:
    q = select(KanaCard).where(KanaCard.user_id == user.id)
    if mode:
        q = q.where(KanaCard.mode == mode)
    return list(db.scalars(q))


def known(db: Session, user: User) -> set[str]:
    """The kana the learner reads: their sound card is in review (two right answers, or the kana check)."""
    return set(db.scalars(select(KanaCard.char).where(
        KanaCard.user_id == user.id, KanaCard.mode == SOUND, KanaCard.state == REVIEW)))


def hira_keys() -> list[str]:
    return kc.content().keys("hira")


def hiragana_done(read: set[str]) -> bool:
    return set(hira_keys()) <= read


def can_read(text: str, read: set[str]) -> bool:
    """Every kana of `text` is one the learner reads (kanji and punctuation aside)."""
    return all(u in read for u in kc.units(text))


def readable_word(item: Item, read: set[str], hira_done: bool) -> bool:
    """A word a beginner can be given: its reading in kana they read; while the hiragana are not all known, only a
    word written without kanji (nothing on its card they cannot read)."""
    if not item.reading or not can_read(item.reading, read) or not can_read(item.jp, read):
        return False
    return hira_done or not has_kanji(item.jp)


def progress(db: Session, user: User, now: datetime | None = None) -> dict:
    """Rows (lessons) of each script fully read, for Home's quiet line, /me and the night digest."""
    read = known(db, user)
    content = kc.content()
    out: dict = {"read": len(read)}
    for script in ("hira", "kata"):
        lessons = [lesson for lesson in content.lessons if lesson.script == script]
        out[script] = {
            "rows_done": sum(1 for lesson in lessons if all(k.k in read for k in lesson.kana)),
            "rows": len(lessons),
            "kana_read": sum(1 for lesson in lessons for k in lesson.kana if k.k in read),
            "kana": sum(len(lesson.kana) for lesson in lessons),
        }
    out["hiragana_done"] = hiragana_done(read)
    if now is not None:
        out["due"] = db.scalar(select(func.count(KanaCard.id)).where(
            KanaCard.user_id == user.id, KanaCard.due <= now)) or 0
    return out


# ------------------------------------------------------------------ the day's kana

def _introduced_today(cards: list[KanaCard], now: datetime, mode: str) -> int:
    today = days.today(now)
    return sum(1 for c in cards if c.mode == mode and days.today(srs.as_utc(c.introduced_at)) == today)


def _new_card(user: User, char: str, mode: str, now: datetime) -> KanaCard:
    return KanaCard(user_id=user.id, char=char, mode=mode, state=int(fsrs.State.Learning), step=0, stability=None,
                    difficulty=None, due=now, last_review=None, reviews=0, lapses=0, introduced_at=now)


def _new_lessons(cards: list[KanaCard], read: set[str], now: datetime) -> list[kc.Lesson]:
    have = {c.char for c in cards if c.mode == SOUND}
    today = days.today(now)
    if any(c.mode == SOUND and not c.reviews and days.today(srs.as_utc(c.introduced_at)) < today for c in cards):
        return []  # an earlier lesson never begun comes back first, alone
    hira_done = hiragana_done(read)
    hira_left = [lesson for lesson in kc.content().lessons if lesson.script == "hira"
                 and any(k.k not in have for k in lesson.kana)]
    if hira_left:
        pool, quota = hira_left, HIRA_PER_DAY
    elif hira_done:
        pool = [lesson for lesson in kc.content().lessons if lesson.script == "kata"
                and any(k.k not in have for k in lesson.kana)]
        quota = KATA_PER_DAY
    else:
        return []  # every hiragana met, not all read yet: reviews only, katakana wait
    left = quota - _introduced_today(cards, now, SOUND)
    out: list[kc.Lesson] = []
    for lesson in pool:
        size = sum(1 for k in lesson.kana if k.k not in have)
        # Whole rows: a row past what is left waits for tomorrow, unless it is the day's first (a row bigger than the
        # quota, as a dakuten row of katakana). Called again the same day, the rows begun today count.
        if size > left and (out or left < quota):
            break
        if left <= 0:
            break
        out.append(lesson)
        left -= size
    return out


def _new_writes(db: Session, user: User, cards: list[KanaCard], now: datetime) -> list[str]:
    left = WRITE_PER_DAY - _introduced_today(cards, now, WRITE)
    if left <= 0:
        return []
    writable = {k.k for _, k in kc.content().entries() if k.write}
    has_write = {c.char for c in cards if c.mode == WRITE}
    today = days.today(now)
    order = {k: n for n, k in enumerate(kc.content().keys())}
    ready = [c.char for c in cards if c.mode == SOUND and c.state == REVIEW and c.char in writable
             and c.char not in has_write and c.last_review is not None
             and days.today(srs.as_utc(c.last_review)) < today]
    return sorted(ready, key=lambda ch: order.get(ch, 0))[:left]


def _options(entry: kc.Kana, lesson: kc.Lesson, rnd: random.Random) -> list[str]:
    """Four romanizations: the right one, then its look-alikes', then others of the same script, all taken from the
    lessons met so far (this one and those before it), so a beginner never meets a sound not taught yet."""
    if lesson.kind == "rule":
        return list(entry.quiz[0].options)
    content = kc.content()
    met = {lsn.id for lsn in content.lessons[: content.lessons.index(lesson) + 1]}
    by_key = content.by_key()
    others: list[str] = []
    for x in entry.look:
        lsn, k = by_key[x]
        if lsn.id in met and k.r != entry.r and k.r not in others:
            others.append(k.r)
    pool = [k.r for lsn, k in content.entries()
            if lsn.id in met and lsn.kind != "rule" and k.r and k.r != entry.r and k.r not in others]
    same = [k.r for k in lesson.kana if k.r and k.r != entry.r and k.r not in others]
    rnd.shuffle(same)
    rnd.shuffle(pool)
    for r in same + pool:
        if len(others) >= 3:
            break
        if r not in others:
            others.append(r)
    opts = [entry.r] + others[:3]
    rnd.shuffle(opts)
    return opts


def _question(card: KanaCard, lang: str, rnd: random.Random) -> dict | None:
    found = kc.content().by_key().get(card.char)
    if found is None:
        return None
    lesson, entry = found
    out = {"char": card.char, "mode": card.mode, "lesson": lesson.id, "script": lesson.script,
           "is_new": card.reviews == 0, "audio": entry.audio}
    if card.mode == WRITE:
        out["r"] = entry.r
        return out
    if lesson.kind == "rule":
        q = rnd.randrange(len(entry.quiz))
        quiz = entry.quiz[q]
        opts = list(quiz.options)
        rnd.shuffle(opts)
        out.update(prompt=quiz.jp, q=q, options=opts)
    else:
        out.update(prompt=entry.k, options=_options(entry, lesson, rnd))
    return out


def lesson_out(lesson: kc.Lesson, lang: str = FR) -> dict:
    return {
        "id": lesson.id, "script": lesson.script, "kind": lesson.kind,
        "note": pick(lesson.note_fr, lesson.note_en, lang) if lesson.note_fr else None,
        "words": [{"jp": w.jp, "r": w.r, "meaning": pick(w.fr, w.en, lang)} for w in lesson.words],
        "kana": [{
            "k": k.k, "r": k.r, "audio": k.audio, "pair": k.pair,
            "trick": pick(k.trick_fr, k.trick_en, lang) if k.trick_fr else None,
            "note": pick(k.note_fr, k.note_en, lang) if k.note_fr else None,
            "examples": [q.jp for q in k.quiz],
        } for k in lesson.kana],
    }


def today(db: Session, user: User, now: datetime, lang: str = FR) -> dict:
    """The day's kana: due cards (sound then write, the most overdue first), then today's new lessons with their
    cards (created once: called again the same Paris day it gives what is left). Idempotent like the session."""
    for _ in range(2):
        cards = _cards(db, user)
        read = {c.char for c in cards if c.mode == SOUND and c.state == REVIEW}
        due_now = [c for c in cards if srs.as_utc(c.due) <= now]
        new_lessons = _new_lessons(cards, read, now) if len(due_now) < NEW_WHEN_DUE_UNDER else []
        have = {(c.char, c.mode) for c in cards}
        added = [_new_card(user, k.k, SOUND, now) for lesson in new_lessons for k in lesson.kana
                 if (k.k, SOUND) not in have]
        added += [_new_card(user, ch, WRITE, now) for ch in _new_writes(db, user, cards, now)]
        if not added:
            break
        db.add_all(added)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()  # a concurrent call created them: read again
    cards = _cards(db, user)
    order = {k: n for n, k in enumerate(kc.content().keys())}
    rnd = random.Random(f"{user.id}:{days.today(now)}")
    due = sorted((c for c in cards if srs.as_utc(c.due) <= now),
                 key=lambda c: (c.reviews == 0, c.mode == WRITE, srs.as_utc(c.due), order.get(c.char, 0)))
    questions = [q for q in (_question(c, lang, rnd) for c in due) if q]
    fresh = {q["lesson"] for q in questions if q["is_new"] and q["mode"] == SOUND}
    by_id = {lesson.id: lesson for lesson in kc.content().lessons}
    lessons = [lesson_out(by_id[i], lang) for i in sorted(fresh, key=lambda i: order.get(by_id[i].kana[0].k, 0))]
    read = {c.char for c in cards if c.mode == SOUND and c.state == REVIEW}
    return {
        "questions": questions,
        "lessons": lessons,
        "progress": progress(db, user),
        "words": readable_words_count(db, user, read),
    }


def home_part(db: Session, user: User, now: datetime) -> dict | None:
    """Home's quiet line and session button for a learner on the path (None for anyone else): rows read, the kana
    due now and the new kana today still holds (nothing created here; GET /api/kana creates them)."""
    if not on_path(user):
        return None
    cards = _cards(db, user)
    read = {c.char for c in cards if c.mode == SOUND and c.state == REVIEW}
    due_now = sum(1 for c in cards if srs.as_utc(c.due) <= now)
    have = {c.char for c in cards if c.mode == SOUND}
    lessons = _new_lessons(cards, read, now) if due_now < NEW_WHEN_DUE_UNDER else []
    fresh = sum(1 for lesson in lessons for k in lesson.kana if k.k not in have)
    p = progress(db, user)
    return {"hiragana_done": p["hiragana_done"], "hira": p["hira"], "kata": p["kata"], "due": due_now,
            "fresh": fresh}


class UnknownKana(Exception):
    pass


def answer(db: Session, user: User, char: str, mode: str, now: datetime, *, choice: str | None = None,
           q: int | None = None, ok: bool | None = None, shadow: bool = False) -> dict:
    """One answer, judged here: a sound chosen among four (the right romanization, or for a rule the right reading of
    its example word `q`), or a kana written by hand (`ok` from the recognizer on the device; the shadow shown caps it
    at Hard). Right: Good; wrong: Again. Raises UnknownKana for a card the learner does not have."""
    card = db.scalar(select(KanaCard).where(KanaCard.user_id == user.id, KanaCard.char == char, KanaCard.mode == mode))
    found = kc.content().by_key().get(char)
    if card is None or found is None:
        raise UnknownKana(char)
    lesson, entry = found
    if mode == SOUND:
        if lesson.kind == "rule":
            if q is None or not 0 <= q < len(entry.quiz):
                raise UnknownKana(char)
            right = entry.quiz[q].options[0]
        else:
            right = entry.r
        correct = choice == right
        rating = 3 if correct else 1
    else:
        right = entry.r
        correct = bool(ok)
        rating = (2 if shadow else 3) if correct else 1
    was_review = card.state == REVIEW
    srs.schedule(card, rating, now)
    card.reviews = (card.reviews or 0) + 1
    if rating == 1 and was_review:
        card.lapses = (card.lapses or 0) + 1
    db.commit()
    return {"ok": correct, "answer": right, "known": card.mode == SOUND and card.state == REVIEW,
            "due": srs.as_utc(card.due)}


# ------------------------------------------------------------------ the kana check of the placement

def check_rows(lang: str = FR) -> list[dict]:
    """The rows of the kana check: base hiragana, then dakuten and handakuten, each with its kana and four sounds
    (the check is a self-placement judged on the device, like the word placement)."""
    rnd = random.Random("check")
    out = []
    for lesson in kc.content().lessons:
        if lesson.script != "hira" or lesson.kind not in CHECK_KINDS:
            continue
        out.append({"id": lesson.id, "kana": [{"k": k.k, "r": k.r, "options": _options(k, lesson, rnd)}
                                              for k in lesson.kana]})
    return out


def save_check(db: Session, user: User, read: list[str], now: datetime) -> int:
    """The kana the check found read get a sound card straight in review (rated Easy, as the placement does for known
    words, without a log): they are never taught again, only reviewed. Others stay for the path."""
    allowed = {k["k"] for row in check_rows() for k in row["kana"]}
    chars = [c for c in dict.fromkeys(read) if c in allowed]
    for _ in range(2):
        have = set(db.scalars(select(KanaCard.char).where(KanaCard.user_id == user.id, KanaCard.mode == SOUND)))
        added = 0
        for ch in chars:
            if ch in have:
                continue
            card = _new_card(user, ch, SOUND, now)
            card.introduced_at = datetime(1970, 1, 1, tzinfo=now.tzinfo)  # outside the day's quota, as the placement
            srs.schedule(card, 4, now, fuzz=False)
            card.reviews = 1
            db.add(card)
            added += 1
        try:
            db.commit()
            return added
        except IntegrityError:
            db.rollback()
    return 0


# ------------------------------------------------------------------ the words a beginner reads

def _unseen_words(db: Session, user: User) -> list[Item]:
    has_card = select(Card.item_id).where(Card.user_id == user.id, Card.kind == srs.MEANING)
    return list(db.scalars(select(Item).where(Item.kind == "word", Item.id.not_in(has_card))
                           .order_by(Item.freq_rank, Item.id)))


def readable_words_count(db: Session, user: User, read: set[str] | None = None) -> int:
    read = known(db, user) if read is None else read
    if not read:
        return 0
    done = hiragana_done(read)
    return sum(1 for i in _unseen_words(db, user) if readable_word(i, read, done))


def readable_filter(db: Session, user: User) -> tuple[set[str], bool]:
    read = known(db, user)
    return read, hiragana_done(read)


def placement_pool(db: Session, user: User) -> list[Item]:
    """The word placement of a learner on the path: only words whose reading they can read (any word, kanji or not:
    the reading is shown under it)."""
    read = known(db, user)
    words = db.scalars(select(Item).where(Item.kind == "word").order_by(Item.freq_rank, Item.id)).all()
    return [i for i in words if i.reading and can_read(i.reading, read)]


def digest(db: Session, user: User, now: datetime) -> dict | None:
    """The night digest's `kana`: where a learner on the path stands (counts only); null for one who reads kana."""
    if not on_path(user):
        return None
    p = progress(db, user, now)
    lapses = db.scalar(select(func.coalesce(func.sum(KanaCard.lapses), 0)).where(
        KanaCard.user_id == user.id, KanaCard.last_review >= now - timedelta(days=14))) or 0
    return {"level": effective_level(user), **p, "lapses_14d": int(lapses)}
