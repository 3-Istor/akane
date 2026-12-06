import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.content.jlpt import load_bank, load_listening
from app.content.packs import item_data, load_packs
from app.content.scenes import load as load_scenes
from app.content.monde import load as load_monde
from app.content.episodes import load as load_episodes
from app.content.monde_check import vocab as monde_vocab
from app.content.schema import load_stories, load_words
from app.content import atelier as atelier_content
from app.content import kanji as kanji_content
from app.content import twins as twins_content
from app.content import expressions as expressions_content
from app.content import kana as kana_content
from app.content import quartiers as quartiers_content
from app.content import origins as origins_content
from app.content import news as news_content
from app.content import calendrier as calendrier_content
from app.models import Item, Story

DEFAULT_CONTENT_DIR = Path(__file__).resolve().parents[2] / "content"


@dataclass
class SyncReport:
    words_added: int = 0
    words_updated: int = 0
    stories_added: int = 0
    stories_updated: int = 0
    jlpt_items: int = 0
    pack_words_added: int = 0


def _upsert(db: Session, model, existing: dict, data: dict) -> str:
    row = existing.get(data["slug"])
    if row is None:
        db.add(model(**data))
        return "added"
    changed = False
    for k, v in data.items():
        if getattr(row, k) != v:
            setattr(row, k, v)
            changed = True
    return "updated" if changed else "same"


def _themes_of(words_dir: Path) -> dict[str, str]:
    """slug -> theme (the file stem) of every word."""
    return {w["slug"]: p.stem for p in sorted(Path(words_dir).glob("*.json"))
            for w in json.loads(p.read_text(encoding="utf-8")) if isinstance(w, dict) and "slug" in w}


def sync(db: Session, content_dir: Path = DEFAULT_CONTENT_DIR) -> SyncReport:
    content_dir = Path(content_dir)
    words = load_words(content_dir / "words")
    stories = load_stories(content_dir / "stories", {w.slug for w in words})
    # The JLPT bank stays in its files (read by the app); a broken one stops the release here.
    jlpt = load_bank(content_dir / "jlpt" / "items", {w.slug for w in words})
    load_listening(content_dir / "jlpt" / "listening")
    # The scenes stay in their file too; a broken one stops the release here.
    if (content_dir / "scenes" / "scenes.json").exists():
        load_scenes(content_dir / "scenes" / "scenes.json", {w.slug for w in words}, {s.slug for s in stories})
    packs = load_packs(content_dir / "packs", {w.slug for w in words}, {w.freq_rank for w in words})
    # Le monde (zones, inhabitants, objects, quests) stays in its files too; a broken one stops the release here.
    if (content_dir / "monde").exists():
        known, monde_pack = monde_vocab(words, packs)
        world = load_monde(content_dir / "monde", known, monde_pack)
        # Les épisodes (the lore's arcs) stay in their files too, checked against the words and the world here.
        if (content_dir / "episodes").exists():
            load_episodes(content_dir / "episodes", world, known, monde_pack)
    # Les jumeaux written by hand stay in their file (read by the app); checked against the words here.
    if (content_dir / "twins.json").exists():
        twins_content.load(content_dir / "twins.json", {w.slug for w in words})
    # L'atelier des composants: its path must be the one tools/kanji/build_atelier.py writes from kanji.json, and its
    # hand-written notes must name components and kanji of that path.
    kanji_dir = content_dir / "kanji"
    if (kanji_dir / "atelier.json").exists():
        kc = kanji_content.load(kanji_dir / "kanji.json", kanji_dir / "meanings.json", kanji_dir / "keywords.json")
        atelier_content.load(kanji_dir / "atelier.json", kanji_dir / "atelier-notes.json", kc,
                             kanji_dir / "atelier-stories.json")
    # Écrire, le parcours: the expressions to write stay in their file (read by the app); checked here.
    if (content_dir / "writing" / "expressions.json").exists():
        expressions_content.load(content_dir / "writing" / "expressions.json")
    # Le chemin des kana: the lessons stay in their file (read by the app); checked here.
    if (content_dir / "kana" / "kana.json").exists():
        kana_content.load(content_dir / "kana" / "kana.json")
    # Les quartiers (districts and the rings of their words) stay in their files; checked against the words here.
    if (content_dir / "quartiers.json").exists():
        themes = _themes_of(content_dir / "words")
        quartiers_content.load(content_dir, themes, {s.slug for s in stories})
    # Pourquoi ce kanji, pourquoi ce mot: the origins stay in their file; checked against the kanji and the words here.
    origins_file = content_dir / "kanji" / "origins.json"
    if origins_file.exists():
        kanji_chars = set(json.loads((content_dir / "kanji" / "kanji.json").read_text(encoding="utf-8"))["kanji"])
        origins_content.load(origins_file, kanji_chars, {w.slug for w in words})
    # Les nouveautés: the entries stay in their file (read by the app); a broken one stops the release here.
    if (content_dir / "news.json").exists():
        news_content.load(content_dir / "news.json")
    # Le calendrier d'Akane: sekki, kō and festivals with their dates stay in their file; checked against the words here.
    if (content_dir / "calendrier.json").exists():
        calendrier_content.load(content_dir / "calendrier.json", {w.slug: w.jp for w in words})
    report = SyncReport(jlpt_items=len(jlpt))

    items = {i.slug: i for i in db.scalars(select(Item))}
    for w in words:
        res = _upsert(db, Item, items, {**w.model_dump(), "kind": "word"})
        if res == "added":
            report.words_added += 1
        elif res == "updated":
            report.words_updated += 1
    # Themed packs (kind "pack"): out of the daily new words and the placement test.
    for pack in packs:
        for w in pack.new_words():
            res = _upsert(db, Item, items, item_data(pack, w))
            if res == "added":
                report.pack_words_added += 1
            elif res == "updated":
                report.words_updated += 1
    db.flush()

    existing = {s.slug: s for s in db.scalars(select(Story))}
    for s in stories:
        # Segments drop their empty keys; an English field, a quiz or a mystery taken out of the file is emptied.
        data = {"title_en": None, "translation_en": None, "quiz": None, "mystery": None,
                **s.model_dump(exclude_none=True)}
        res = _upsert(db, Story, existing, data)
        if res == "added":
            report.stories_added += 1
        elif res == "updated":
            report.stories_updated += 1
    db.flush()
    return report


def main() -> int:
    from app.database import SessionLocal

    if SessionLocal is None:
        print("database disabled, content sync skipped")
        return 0
    with SessionLocal() as db:
        report = sync(db, DEFAULT_CONTENT_DIR)
        db.commit()
    print(json.dumps({"event": "content_sync", **asdict(report)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
