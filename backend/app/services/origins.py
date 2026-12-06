"""Pourquoi ce kanji, pourquoi ce mot: the explanations of origins.json in the language of the request."""
from __future__ import annotations

from app.content import origins as content
from app.schemas.kanji import KanjiOriginOut, OriginIndexOut, OriginPartOut, WordOriginOut
from app.services.language import pick


def kanji_origin(ch: str, lang: str) -> KanjiOriginOut | None:
    e = content.content().kanji.get(ch)
    if e is None:
        return None
    return KanjiOriginOut(
        type=e["type"],
        parts=[OriginPartOut(char=p["c"], role=p["role"], meaning=pick(p["fr"], p["en"], lang)) for p in e.get("parts", [])],
        text=pick(e["fr"], e["en"], lang), variant=e.get("variant"), src=e["src"],
    )


def word_origin(slug: str, lang: str) -> WordOriginOut | None:
    e = content.content().words.get(slug)
    if e is None:
        return None
    literal = pick(e.get("literal_fr"), e.get("literal_en"), lang)
    return WordOriginOut(slug=slug, literal=literal, text=pick(e["fr"], e["en"], lang), src=e["src"])


def index() -> OriginIndexOut:
    return OriginIndexOut(words=sorted(content.content().words))
