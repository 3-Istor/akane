"""Écrire pour de vrai (docs/superpowers/specs/2026-12-03-ecrire-design.md): what to write (short sentences of
the stories read, words to dictate) and each learner's private record of the characters written wrong.
The handwriting is recognised on the device (KanjiCanvas); the server only keeps the verdicts it is sent."""
from __future__ import annotations

import re
from datetime import datetime, timezone

import fsrs
from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.content import kanji as kanji_content
from app.models import Card, Item, Story, StoryRead, User, WritingCard, WritingChar
from app.schemas.writing import (AttemptIn, MissesOut, MissOut, ReviewIn, ReviewOut, SentenceOut, SentencesOut, TokenOut,
                                 WordOut, WordsOut)
from app.schemas.writing import _writable as writable
from app.services.events import flags_of
from app.services.kanji import met_kanji
from app.services import srs
from app.services.language import pick

MAX_SENTENCE = 12  # characters to write in one sentence
MAX_WORD = 8
MAX_WORDS = 12
MAX_SENTENCES = 40
MAX_KANJI_QUERY = 10
# A character "keeps being missed": missed at least twice, and not written right three times in a row since.
LIST_MISSES = 2
LIST_UNTIL_STREAK = 3
MAX_LISTED = 30
# Écrire, pas à pas: a dictation brings the words due first, then at most this many new words (a new word is traced
# over its shadow three times and written twice from memory: five writings).
NEW_PER_ROUND = 3
# The shadow shown during a step from memory (the malus): the highest rating kept, by stage. In review, Hard would
# still push the item further away with FSRS: only Again brings it back soon.
SHADOW_CAP = {"new": 2, "learning": 2, "review": 1}

ENDS = {"。", "！", "？", "!", "?"}
QUOTES = {"「", "」", "『", "』", "“", "”"}
FR_SPLIT = re.compile(r"(?<=[.!?…])\s+")
FR_QUOTES = re.compile(r"[«»“”\"]")


def require_flag(user: User) -> None:
    if not flags_of(user).get("writing", True):
        raise HTTPException(status_code=403, detail="Writing is switched off in the Labo")


def is_kanji(ch: str) -> bool:
    return "一" <= ch <= "鿿" or "㐀" <= ch <= "䶿"


def writable_count(text: str) -> int:
    return sum(1 for ch in text if writable(ch))


def _fr_sentences(line: str) -> list[str]:
    plain = FR_QUOTES.sub("", line).strip()
    return [s.strip() for s in FR_SPLIT.split(plain) if s.strip()]


def split_sentences(segments: list[dict], translation: str | None) -> list[dict]:
    """The story's sentences, in order: {text, tokens: [segment], fr}. Lines (segments "\\n") pair with the
    translation's lines; a sentence gets its translation only when both lines hold as many sentences."""
    lines: list[list[dict]] = [[]]
    for seg in segments:
        if seg.get("t") == "\n":
            lines.append([])
        else:
            lines[-1].append(seg)
    lines = [line for line in lines if any(writable(ch) for seg in line for ch in seg.get("t", ""))]
    fr_lines = [x for x in (translation or "").split("\n") if x.strip()]
    paired = len(fr_lines) == len(lines)
    out = []
    for n, line in enumerate(lines):
        sentences: list[list[dict]] = [[]]
        for seg in line:
            if seg.get("t") in QUOTES:
                continue
            sentences[-1].append(seg)
            if seg.get("t") in ENDS:
                sentences.append([])
        sentences = [s for s in sentences if any(writable(ch) for seg in s for ch in seg.get("t", ""))]
        fr = _fr_sentences(fr_lines[n]) if paired else []
        same = len(fr) == len(sentences)
        for k, tokens in enumerate(sentences):
            out.append({"text": "".join(seg["t"] for seg in tokens), "tokens": tokens, "fr": fr[k] if same else None})
    return out


def _tokens(tokens: list[dict], met: dict[str, bool]) -> list[TokenOut]:
    out = []
    for seg in tokens:
        kanji = [ch for ch in seg["t"] if is_kanji(ch)]
        r = seg.get("r") if kanji else None
        out.append(TokenOut(t=seg["t"], r=r, accept_kana=bool(kanji and r and not all(ch in met for ch in kanji))))
    return out


def sentences(db: Session, user: User, lang: str, story_slug: str | None, now: datetime | None = None) -> SentencesOut:
    read_ids = set(db.scalars(select(StoryRead.story_id).where(StoryRead.user_id == user.id)))
    if story_slug is not None:
        story = db.scalar(select(Story).where(Story.slug == story_slug))
        if story is None:
            raise HTTPException(status_code=404, detail="No such story")
        if story.id not in read_ids:
            raise HTTPException(status_code=409, detail="Read the story first")
        stories = [story]
    else:
        stories = db.scalars(select(Story).where(Story.id.in_(read_ids)).order_by(Story.sort_order)).all() if read_ids else []
    met = met_kanji(db, user)
    now = now or datetime.now(timezone.utc)
    found = []
    for story in stories:
        translation = pick(story.translation_fr, story.translation_en, lang)
        title = pick(story.title_fr, story.title_en, lang)
        for i, s in enumerate(split_sentences(story.segments, translation)):
            if not 0 < writable_count(s["text"]) <= MAX_SENTENCE:
                continue
            found.append((f"{story.slug}:{i}", story, title, s))
    cards = cards_of(db, user, [sentence_key(f[0]) for f in found])
    out = []
    for sid, story, title, s in found:
        card = cards.get(sentence_key(sid))
        out.append(SentenceOut(id=sid, story_slug=story.slug, story_title=title, text=s["text"],
                               tokens=_tokens(s["tokens"], met), fr=s["fr"], key=sentence_key(sid),
                               stage=stage_of(card), intervals=intervals(card, now)))
    # Due first (oldest due first), then new, then the others (free practice); the story order within each.
    def rank(x: SentenceOut):
        card = cards.get(x.key)
        if is_due(card, now):
            return (0, srs.as_utc(card.due))
        return (1 if card is None else 2, now)
    out.sort(key=rank)
    return SentencesOut(sentences=out[:MAX_SENTENCES])


# ---------------------------------------------------------------- handwriting cards (Écrire, pas à pas)

def word_key(slug: str) -> str:
    return f"w:{slug}"


def sentence_key(sentence_id: str) -> str:
    return f"s:{sentence_id}"


def stage_of(card: WritingCard | None) -> str:
    if card is None:
        return "new"
    return "review" if card.state == int(fsrs.State.Review) else "learning"


def fresh_card(user_id: int, key: str, now: datetime) -> WritingCard:
    return WritingCard(user_id=user_id, key=key, state=int(fsrs.State.Learning), step=0, stability=None,
                       difficulty=None, due=now, last_review=None, reviews=0, shadows=0, created_at=now)


def intervals(card: WritingCard | None, now: datetime) -> dict[str, int]:
    preview = srs.preview_intervals(card if card is not None else fresh_card(0, "", now), now)
    return {str(r): s for r, s in preview.items()}


def cards_of(db: Session, user: User, keys) -> dict[str, WritingCard]:
    keys = list(set(keys))
    if not keys:
        return {}
    return {c.key: c for c in db.scalars(
        select(WritingCard).where(WritingCard.user_id == user.id, WritingCard.key.in_(keys)))}


def is_due(card: WritingCard | None, now: datetime) -> bool:
    return card is not None and srs.as_utc(card.due) <= now


def capped(rating: int, stage: str, shadow: bool) -> int:
    return min(rating, SHADOW_CAP[stage]) if shadow else rating


def _check_key(db: Session, user: User, key: str) -> None:
    kind, _, rest = key.partition(":")
    if kind in ("k", "e"):
        from app.services.writing_path import check_key  # Écrire, le parcours: a kanji or an expression

        check_key(key)
        return
    if kind == "w":
        item = db.scalar(select(Item).where(Item.slug == rest, Item.kind.in_(("word", "pack"))))
        if item is None:
            raise HTTPException(status_code=404, detail="No such word")
        return
    slug, _, n = rest.rpartition(":")
    story = db.scalar(select(Story).where(Story.slug == slug))
    if story is None:
        raise HTTPException(status_code=404, detail="No such story")
    if db.scalar(select(StoryRead.id).where(StoryRead.user_id == user.id, StoryRead.story_id == story.id)) is None:
        raise HTTPException(status_code=409, detail="Read the story first")
    if not 0 <= int(n) < len(split_sentences(story.segments, None)):
        raise HTTPException(status_code=404, detail="No such sentence")


def review(db: Session, user: User, body: ReviewIn, now: datetime) -> ReviewOut:
    """The learner's own rating after the last step of a written item: one FSRS review of its handwriting card
    (made on the first rating). The shadow's malus is applied here, whatever the client sent."""
    _check_key(db, user, body.key)
    card = cards_of(db, user, [body.key]).get(body.key)
    stage = stage_of(card)
    if card is None:
        card = fresh_card(user.id, body.key, now)
        db.add(card)
    rating = capped(body.rating, stage, body.shadow)
    srs.schedule(card, rating, now)
    card.reviews += 1
    if body.shadow:
        card.shadows += 1
    db.commit()
    return ReviewOut(key=body.key, stage=stage_of(card), rating=rating, due=srs.as_utc(card.due),
                     intervals=intervals(card, now))


def parse_kanji(raw: str | None) -> list[str]:
    if not raw:
        return []
    chars = [c.strip() for c in raw.split(",") if c.strip()]
    if len(chars) > MAX_KANJI_QUERY or any(len(c) != 1 or not is_kanji(c) for c in chars):
        raise HTTPException(status_code=422, detail="kanji: up to ten kanji, comma-separated")
    return chars


def _word(item: Item, met: dict, lang: str, card: WritingCard | None, now: datetime) -> WordOut:
    kanji = [ch for ch in item.jp if is_kanji(ch)]
    return WordOut(slug=item.slug, jp=item.jp, reading=item.reading, meaning=pick(item.meaning_fr, item.meaning_en, lang),
                   accept_kana=bool(kanji and not all(ch in met for ch in kanji)), key=word_key(item.slug),
                   stage=stage_of(card), intervals=intervals(card, now))


def words(db: Session, user: User, lang: str, kanji: list[str], now: datetime | None = None) -> WordsOut:
    """Words to dictate. Without `kanji`: the learner's words whose handwriting card is due (oldest due first), then
    at most NEW_PER_ROUND words never written (newest first); a word in review not due yet does not come.
    With `kanji`: the words with one of them, the learner's own first, then by frequency, whatever their stage."""
    now = now or datetime.now(timezone.utc)
    met = met_kanji(db, user)
    mine = select(Card.item_id).where(Card.user_id == user.id)
    kinds = Item.kind.in_(("word", "pack"))
    short = func.length(Item.jp) <= MAX_WORD
    if not kanji:
        latest = func.max(Card.introduced_at)
        rows = db.execute(
            select(Item).join(Card, Card.item_id == Item.id).where(Card.user_id == user.id, kinds, short)
            .group_by(Item.id).order_by(latest.desc(), Item.freq_rank)
        ).scalars().all()
        cards = {c.key: c for c in db.scalars(
            select(WritingCard).where(WritingCard.user_id == user.id, WritingCard.key.like("w:%")))}
        due = sorted((i for i in rows if is_due(cards.get(word_key(i.slug)), now)),
                     key=lambda i: srs.as_utc(cards[word_key(i.slug)].due))
        new = [i for i in rows if word_key(i.slug) not in cards][:NEW_PER_ROUND]
        chosen = (due + new)[:MAX_WORDS]
        return WordsOut(words=[_word(i, met, lang, cards.get(word_key(i.slug)), now) for i in chosen])
    has = [Item.jp.contains(ch) for ch in kanji]
    rows = db.execute(
        select(Item).where(kinds, short, or_(*has))
        .order_by(Item.id.in_(mine).desc(), Item.freq_rank).limit(MAX_WORDS)
    ).scalars().all()
    cards = cards_of(db, user, [word_key(i.slug) for i in rows])
    return WordsOut(words=[_word(i, met, lang, cards.get(word_key(i.slug)), now) for i in rows])


def record(db: Session, user: User, body: AttemptIn, now: datetime) -> None:
    rows = {w.char: w for w in db.scalars(
        select(WritingChar).where(WritingChar.user_id == user.id, WritingChar.char.in_({c.char for c in body.chars}))
    )}
    for c in body.chars:
        row = rows.get(c.char)
        if row is None:
            row = WritingChar(user_id=user.id, char=c.char, attempts=0, misses=0, streak=0, updated_at=now)
            db.add(row)
            rows[c.char] = row
        row.attempts += 1
        if c.ok:
            row.streak += 1
        else:
            row.misses += 1
            row.streak = 0
            row.last_missed_at = now
        row.updated_at = now
    db.commit()


def misses(db: Session, user: User, lang: str) -> MissesOut:
    rows = db.scalars(
        select(WritingChar).where(
            WritingChar.user_id == user.id, WritingChar.misses >= LIST_MISSES, WritingChar.streak < LIST_UNTIL_STREAK
        ).order_by(WritingChar.streak, WritingChar.misses.desc(), WritingChar.last_missed_at.desc(), WritingChar.char)
    ).all()
    known = kanji_content.content().kanji
    kanji, kana = [], []
    for row in rows:
        if is_kanji(row.char):
            k = known.get(row.char)
            meaning = pick(k["meaning_fr"], k["meaning_en"], lang) if k else None
            kanji.append(MissOut(char=row.char, misses=row.misses, attempts=row.attempts, meaning=meaning))
        else:
            kana.append(MissOut(char=row.char, misses=row.misses, attempts=row.attempts))
    return MissesOut(kanji=kanji[:MAX_LISTED], kana=kana[:MAX_LISTED])
