"""The language of a response: French or English.

The learner's choice in the profile wins (`users.language`); without one, the
browser's Accept-Language (the app sends the language it shows); otherwise
French. Translated fields fall back to French when the English is missing.
"""
from fastapi import Depends, Request

from app.models import User
from app.security import current_user

FR = "fr"
EN = "en"
LANGUAGES = (FR, EN)

# Parts of speech as written in the content (French) -> English label.
POS_EN = {
    "nom": "noun",
    "verbe": "verb",
    "adjectif-i": "i-adjective",
    "adjectif-na": "na-adjective",
    "adverbe": "adverb",
    "compteur": "counter",
    "expression": "expression",
    "nombre": "number",
    "pronom": "pronoun",
    "particule-phrase": "sentence particle",
}


def from_accept_language(header: str | None) -> str | None:
    """The first language of the header (by weight, then order) that is fr or en."""
    ranked = []
    for n, part in enumerate((header or "").split(",")):
        tag, _, params = part.strip().partition(";")
        primary = tag.strip().lower().split("-")[0]
        q = 1.0
        for param in params.split(";"):
            key, _, value = param.strip().partition("=")
            if key.strip() == "q":
                try:
                    q = float(value)
                except ValueError:
                    q = 0.0
        if primary in LANGUAGES and q > 0:
            ranked.append((-q, n, primary))
    return min(ranked)[2] if ranked else None


def resolve(setting: str | None, header: str | None) -> str:
    if setting in LANGUAGES:
        return setting
    return from_accept_language(header) or FR


def get_lang(request: Request, user: User = Depends(current_user)) -> str:
    return resolve(user.language, request.headers.get("accept-language"))


def pick(fr: str | None, en: str | None, lang: str) -> str | None:
    """The English text when asked for and present, else the French one."""
    return en if lang == EN and en else fr


def pos_label(pos: str, lang: str) -> str:
    return POS_EN.get(pos, pos) if lang == EN else pos


def item_fields(item, lang: str) -> dict:
    """A word's fields as the API sends them: the French-named fields carry the
    text in `lang` (French when the English is missing)."""
    return {
        "slug": item.slug,
        "jp": item.jp,
        "reading": item.reading,
        "meaning_fr": pick(item.meaning_fr, item.meaning_en, lang),
        "pos": pos_label(item.pos, lang),
        "example_jp": item.example_jp,
        "example_fr": pick(item.example_fr, item.example_en, lang) if item.example_jp is not None else item.example_fr,
    }


def segments(raw: list, lang: str) -> list:
    """Story segments with the gloss in `lang` in `g`; `ge` never leaves the server."""
    out = []
    for seg in raw:
        if not isinstance(seg, dict):
            out.append(seg)
            continue
        seg = dict(seg)
        en = seg.pop("ge", None)
        if lang == EN and en:
            seg["g"] = en
        out.append(seg)
    return out
