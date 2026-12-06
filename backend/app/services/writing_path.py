"""Écrire, le parcours (docs/superpowers/specs/2026-12-06-ecrire-parcours-design.md): kanji one by one from simple to
complex, everyday expressions and onomatopoeia, then the sentences of the stories read; and the day's writing slot
of the session (the cards due first, then a few new items of the path). Each written item has its handwriting card
in writing_cards (app/services/writing.py), as the words and sentences of Écrire, pas à pas."""
from __future__ import annotations

import json
from datetime import datetime, time, timezone
from functools import lru_cache
from pathlib import Path

import fsrs
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.content import expressions as expressions_content
from app.content import kanji as kanji_content
from app.models import Card, Event, Item, Story, StoryRead, User, WritingCard
from app.schemas.writing import (ExampleWord, ExpressionInfo, ExpressionsOut, KanjiInfo, KanjiPathOut, PathItemOut,
                                 PlainToken, TodayOut, TokenOut)
from app.services import days, events, srs
from app.services.kanji import met_kanji
from app.services.language import pick
from app.services.writing import (MAX_SENTENCE, intervals, is_due, is_kanji, sentence_key, split_sentences,
                                  stage_of, word_key, writable_count)

ATELIER_FILE = Path(__file__).resolve().parents[2] / "content" / "kanji" / "atelier.json"

# The day's slot: the cards due first (oldest first), then at most this many new items of each kind, less those begun
# today (a reload never offers more).
MAX_DUE = 12
NEW_KANJI = 2
NEW_EXPRESSIONS = 1
NEW_SENTENCES = 1
DEFAULT_MINUTES = 15
MINUTES = (0, 5, 10, 15)
# Pratiquer: the kanji due, then the next ones of the path; the expressions due, then new ones, then the others.
PRACTICE_NEW = 3
MAX_PRACTICE = 40
# Stroke slices of the kanji path: 1-4, 5-7, 8-10, 11 and more.
STROKE_SLICES = (4, 7, 10)


def kanji_key(char: str) -> str:
    return f"k:{char}"


def expression_key(xid: str) -> str:
    return f"e:{xid}"


def minutes_of(user: User) -> int:
    value = getattr(user, "writing_minutes", None)
    return DEFAULT_MINUTES if value is None else value


# ---------------------------------------------------------------- the kanji path

def _atelier_paliers(path: Path = ATELIER_FILE) -> tuple[dict[str, int], dict[str, int], int]:
    """The hook of l'atelier des composants (branch `atelier-composants`, not on main when this was written):
    backend/content/kanji/atelier.json as {"paliers": [{"components": ["亻" | {"c": "亻"}, ...], "kanji"?: [...]}]}.
    -> (component -> palier, kanji -> palier, number of paliers). Missing, unreadable or of another shape: empty,
    every kanji then on palier 0. The only function to adapt if the atelier's final shape differs."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        paliers = data["paliers"] if isinstance(data, dict) else None
        if not isinstance(paliers, list):
            return {}, {}, 0
        comps: dict[str, int] = {}
        chars: dict[str, int] = {}
        for n, palier in enumerate(paliers):
            if not isinstance(palier, dict):
                continue
            for c in palier.get("components") or []:
                c = c.get("c") if isinstance(c, dict) else c
                if isinstance(c, str) and c:
                    comps.setdefault(c, n)
            for c in palier.get("kanji") or []:
                if isinstance(c, str) and c:
                    chars.setdefault(c, n)
        return comps, chars, len(paliers)
    except (OSError, ValueError, KeyError, TypeError):
        return {}, {}, 0


def palier_of(char: str, components: list[str], atelier=None) -> int:
    """A kanji comes once all its components were learned in the atelier: the highest palier of its components (one in
    no palier counts as the one after the last). 0 for every kanji while there is no atelier."""
    comps, chars, n = atelier if atelier is not None else _atelier_paliers()
    if not n:
        return 0
    if char in chars:
        return chars[char]
    return max((comps.get(c, n) for c in components), default=0)


def stroke_slice(strokes: int) -> int:
    return sum(1 for edge in STROKE_SLICES if strokes > edge)


@lru_cache(maxsize=1)
def kanji_rank() -> dict[str, tuple]:
    """kanji -> its place on the path (smaller first): atelier palier, stroke slice, the profit of its components (how
    many of Akane's kanji share them, the most first), strokes, the order of the file."""
    c = kanji_content.content()
    comps = {ch: [x["c"] for x in k.get("components") or []] for ch, k in c.kanji.items()}
    freq: dict[str, int] = {}
    for parts in comps.values():
        for part in set(parts):
            freq[part] = freq.get(part, 0) + 1
    atelier = _atelier_paliers()
    out = {}
    for n, (ch, k) in enumerate(c.kanji.items()):
        strokes = len(k["strokes"])
        profit = sum(freq.get(part, 0) for part in set(comps[ch]))
        out[ch] = (palier_of(ch, comps[ch], atelier), stroke_slice(strokes), -profit, strokes, n)
    return out


def path_order(chars) -> list[str]:
    rank = kanji_rank()
    return sorted((c for c in chars if c in rank), key=lambda c: rank[c])


# ---------------------------------------------------------------- items

def _own_words(db: Session, user: User) -> list[Item]:
    """The learner's words with a card, newest first (examples of a kanji, words due)."""
    return db.scalars(
        select(Item).join(Card, Card.item_id == Item.id).where(Card.user_id == user.id, Item.kind.in_(("word", "pack")))
        .group_by(Item.id).order_by(Item.freq_rank)
    ).all()


def _kanji_item(char: str, card: WritingCard | None, words: list[Item], lang: str, now: datetime,
                db: Session | None = None) -> PathItemOut | None:
    k = kanji_content.content().kanji.get(char)
    if k is None:
        return None
    word = next((w for w in words if char in w.jp and len(w.jp) > 1), None) or next((w for w in words if char in w.jp), None)
    if word is None and db is not None:
        word = db.scalar(select(Item).where(Item.kind == "word", Item.jp.contains(char)).order_by(Item.freq_rank).limit(1))
    example = ExampleWord(jp=word.jp, reading=word.reading, meaning=pick(word.meaning_fr, word.meaning_en, lang)) if word else None
    meaning = pick(k.get("meaning_fr"), k.get("meaning_en"), lang)
    return PathItemOut(
        key=kanji_key(char), kind="kanji", stage=stage_of(card), intervals=intervals(card, now),
        tokens=[TokenOut(t=char, r=None, accept_kana=False)], text=char, meaning=meaning,
        kanji=KanjiInfo(char=char, meaning=meaning, on=k.get("on") or [], kun=k.get("kun") or [], strokes=k["strokes"],
                        example=example),
    )


def _expression_item(xid: str, card: WritingCard | None, met: dict, lang: str, now: datetime) -> PathItemOut | None:
    x = expressions_content.content().by_id(xid)
    if x is None:
        return None
    tokens = [TokenOut(t=t.t, r=t.r, accept_kana=bool(t.r and not all(c in met for c in t.t if is_kanji(c))))
              for t in x.tokens]
    return PathItemOut(
        key=expression_key(x.id), kind="expression", stage=stage_of(card), intervals=intervals(card, now),
        tokens=tokens, text=x.text, meaning=pick(x.meaning_fr, x.meaning_en, lang),
        expression=ExpressionInfo(kind=x.kind, reading=x.reading, note=pick(x.note_fr, x.note_en, lang),
                                  example=[PlainToken(t=t.t, r=t.r) for t in x.example.tokens],
                                  example_tr=pick(x.example.fr, x.example.en, lang)),
    )


def _word_item(item: Item, card: WritingCard | None, met: dict, lang: str, now: datetime) -> PathItemOut:
    kanji = [ch for ch in item.jp if is_kanji(ch)]
    return PathItemOut(
        key=word_key(item.slug), kind="word", stage=stage_of(card), intervals=intervals(card, now),
        tokens=[TokenOut(t=item.jp, r=item.reading, accept_kana=bool(kanji and not all(ch in met for ch in kanji)))],
        text=item.jp, meaning=pick(item.meaning_fr, item.meaning_en, lang), slug=item.slug,
    )


def _story_sentences(story: Story, lang: str) -> list[dict]:
    return split_sentences(story.segments, pick(story.translation_fr, story.translation_en, lang))


def _sentence_item(story: Story, n: int, s: dict, card: WritingCard | None, met: dict, lang: str,
                   now: datetime) -> PathItemOut:
    tokens = []
    for seg in s["tokens"]:
        kanji = [ch for ch in seg["t"] if is_kanji(ch)]
        r = seg.get("r") if kanji else None
        tokens.append(TokenOut(t=seg["t"], r=r, accept_kana=bool(kanji and r and not all(ch in met for ch in kanji))))
    return PathItemOut(
        key=sentence_key(f"{story.slug}:{n}"), kind="sentence", stage=stage_of(card), intervals=intervals(card, now),
        tokens=tokens, text=s["text"], fr=s["fr"], story_slug=story.slug,
        story_title=pick(story.title_fr, story.title_en, lang),
    )


def _day_start(now: datetime) -> datetime:
    return datetime.combine(days.today(now), time(0), tzinfo=days.PARIS).astimezone(timezone.utc)


class _Ctx:
    """What the items of one request share, read once."""

    def __init__(self, db: Session, user: User, lang: str, now: datetime):
        self.db, self.user, self.lang, self.now = db, user, lang, now
        self.met = met_kanji(db, user)
        self._words: list[Item] | None = None
        self._read: dict[str, Story] | None = None

    @property
    def words(self) -> list[Item]:
        if self._words is None:
            self._words = _own_words(self.db, self.user)
        return self._words

    @property
    def read_stories(self) -> dict[str, Story]:
        if self._read is None:
            rows = self.db.scalars(
                select(Story).join(StoryRead, StoryRead.story_id == Story.id)
                .where(StoryRead.user_id == self.user.id).order_by(Story.sort_order)
            ).all()
            self._read = {s.slug: s for s in rows}
        return self._read

    def item(self, key: str, card: WritingCard | None) -> PathItemOut | None:
        """The item of a handwriting card's key, or None when it no longer exists (content changed)."""
        kind, _, rest = key.partition(":")
        if kind == "k":
            return _kanji_item(rest, card, self.words, self.lang, self.now)
        if kind == "e":
            return _expression_item(rest, card, self.met, self.lang, self.now)
        if kind == "w":
            item = next((w for w in self.words if w.slug == rest), None)
            if item is None:
                item = self.db.scalar(select(Item).where(Item.slug == rest, Item.kind.in_(("word", "pack"))))
            return _word_item(item, card, self.met, self.lang, self.now) if item is not None else None
        if kind == "s":
            slug, _, n = rest.rpartition(":")
            story = self.read_stories.get(slug)
            if story is None or not n.isdigit():
                return None
            sentences = _story_sentences(story, self.lang)
            if int(n) >= len(sentences):
                return None
            return _sentence_item(story, int(n), sentences[int(n)], card, self.met, self.lang, self.now)
        return None


def _cards(db: Session, user: User) -> dict[str, WritingCard]:
    return {c.key: c for c in db.scalars(select(WritingCard).where(WritingCard.user_id == user.id))}


def _begun_today(cards: dict[str, WritingCard], now: datetime) -> dict[str, int]:
    start = _day_start(now)
    out: dict[str, int] = {}
    for c in cards.values():
        if c.created_at is not None and srs.as_utc(c.created_at) >= start:
            kind = c.key.partition(":")[0]
            out[kind] = out.get(kind, 0) + 1
    return out


def _new_kanji(ctx: _Ctx, cards: dict[str, WritingCard], n: int) -> list[PathItemOut]:
    if n <= 0:
        return []
    out = []
    for ch in path_order(ctx.met):
        if kanji_key(ch) in cards:
            continue
        item = _kanji_item(ch, None, ctx.words, ctx.lang, ctx.now)
        if item is not None:
            out.append(item)
        if len(out) >= n:
            break
    return out


def _new_expressions(ctx: _Ctx, cards: dict[str, WritingCard], n: int) -> list[PathItemOut]:
    if n <= 0:
        return []
    out = []
    for x in expressions_content.content().expressions:
        if expression_key(x.id) not in cards:
            out.append(_expression_item(x.id, None, ctx.met, ctx.lang, ctx.now))
        if len(out) >= n:
            break
    return out


def _known_slugs(db: Session, user: User) -> set[str]:
    """Words whose meaning card is in FSRS review (the learner knows them)."""
    return set(db.scalars(
        select(Item.slug).join(Card, Card.item_id == Item.id)
        .where(Card.user_id == user.id, Card.kind == "meaning", Card.state == int(fsrs.State.Review))
    ))


def _new_sentences(ctx: _Ctx, cards: dict[str, WritingCard], n: int) -> list[PathItemOut]:
    """Sentences of the stories read never written, every word of them (a segment with a slug) known; the oldest
    story first."""
    if n <= 0 or not ctx.read_stories:
        return []
    known = _known_slugs(ctx.db, ctx.user)
    out = []
    for story in ctx.read_stories.values():
        for i, s in enumerate(_story_sentences(story, ctx.lang)):
            if not 0 < writable_count(s["text"]) <= MAX_SENTENCE:
                continue
            if sentence_key(f"{story.slug}:{i}") in cards:
                continue
            slugs = [seg["s"] for seg in s["tokens"] if seg.get("s")]
            if not slugs or not all(slug in known for slug in slugs):
                continue
            out.append(_sentence_item(story, i, s, None, ctx.met, ctx.lang, ctx.now))
            if len(out) >= n:
                return out
    return out


def _due(ctx: _Ctx, cards: dict[str, WritingCard], prefix: str = "", limit: int = MAX_DUE) -> list[PathItemOut]:
    due = sorted((c for c in cards.values() if c.key.startswith(prefix) and is_due(c, ctx.now)),
                 key=lambda c: srs.as_utc(c.due))
    out = []
    for card in due:
        item = ctx.item(card.key, card)
        if item is not None:
            out.append(item)
        if len(out) >= limit:
            break
    return out


SLOT_CLOSED = "writing_slot_close"


def slot_closed(db: Session, user: User, now: datetime) -> bool:
    """The session's slot was closed this Paris day (any device)."""
    return db.scalar(select(Event.id).where(
        Event.user_id == user.id, Event.name == SLOT_CLOSED, Event.created_at >= _day_start(now)).limit(1)) is not None


def close_slot(db: Session, user: User, action: str, now: datetime) -> None:
    """The session's slot is over for the day: a server event (once a day), read back by today()."""
    if not slot_closed(db, user, now):
        events.add_event(db, user, SLOT_CLOSED, now, feature="writing", props={"action": action})
        db.commit()


def today(db: Session, user: User, lang: str, now: datetime) -> TodayOut:
    """The day's writing slot: the handwriting cards due (every kind, oldest first), then the path's new items: kanji,
    an expression, a sentence, less those begun today."""
    ctx = _Ctx(db, user, lang, now)
    cards = _cards(db, user)
    begun = _begun_today(cards, now)
    due = _due(ctx, cards)
    new = (_new_kanji(ctx, cards, NEW_KANJI - begun.get("k", 0))
           + _new_expressions(ctx, cards, NEW_EXPRESSIONS - begun.get("e", 0))
           + _new_sentences(ctx, cards, NEW_SENTENCES - begun.get("s", 0)))
    return TodayOut(minutes=minutes_of(user), items=due + new, due=len(due), new=len(new),
                    closed=slot_closed(db, user, now))


def kanji_path(db: Session, user: User, lang: str, now: datetime, char: str | None = None) -> KanjiPathOut:
    """Kanji un par un: those due, then the next PRACTICE_NEW of the path; with `char`, that kanji alone."""
    ctx = _Ctx(db, user, lang, now)
    cards = {k: c for k, c in _cards(db, user).items() if k.startswith("k:")}
    pool = [c for c in ctx.met if c in kanji_content.content().kanji]
    written = sum(1 for c in pool if kanji_key(c) in cards)
    if char is not None:
        if len(char) != 1 or char not in kanji_content.content().kanji:
            raise HTTPException(status_code=404, detail="Not a kanji of Akane")
        item = _kanji_item(char, cards.get(kanji_key(char)), ctx.words, lang, now, db)
        return KanjiPathOut(items=[item], written=written, pool=len(pool))
    items = _due(ctx, cards, "k:", MAX_PRACTICE) + _new_kanji(ctx, cards, PRACTICE_NEW)
    return KanjiPathOut(items=items, written=written, pool=len(pool))


def expressions(db: Session, user: User, lang: str, now: datetime) -> ExpressionsOut:
    """Expressions: those due, then PRACTICE_NEW new ones (in the file's order), then the others (free practice)."""
    ctx = _Ctx(db, user, lang, now)
    cards = {k: c for k, c in _cards(db, user).items() if k.startswith("e:")}
    due = _due(ctx, cards, "e:", MAX_PRACTICE)
    new = _new_expressions(ctx, cards, PRACTICE_NEW)
    taken = {i.key for i in due + new}
    rest = [_expression_item(x.id, cards.get(expression_key(x.id)), ctx.met, lang, now)
            for x in expressions_content.content().expressions if expression_key(x.id) in cards
            and expression_key(x.id) not in taken]
    every = expressions_content.content().expressions
    return ExpressionsOut(items=(due + new + rest)[:MAX_PRACTICE], written=len(cards), total=len(every))


def check_key(key: str) -> None:
    """404 for a kanji or an expression that is not in Akane's content (POST /api/writing/reviews)."""
    kind, _, rest = key.partition(":")
    if kind == "k" and rest not in kanji_content.content().kanji:
        raise HTTPException(status_code=404, detail="Not a kanji of Akane")
    if kind == "e" and expressions_content.content().by_id(rest) is None:
        raise HTTPException(status_code=404, detail="No such expression")

