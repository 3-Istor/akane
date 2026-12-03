"""Parler pour de vrai (Labo flag `speaking`): everyday scenes practised by building the answer, a self-rating per
task (no FSRS), and the text of a role-play the learner can open in their own Claude account. The app calls no AI:
it only builds a link. Design: docs/superpowers/specs/2026-12-03-parler-design.md."""
from datetime import datetime, timedelta
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.content import scenes as content
from app.models import Card, Item, JlptAttempt, ScenePractice, Story, StoryRead, User
from app.services import events, srs
from app.services.language import EN, FR, pick

FEATURE = "speaking"
ORDER = {"stuck": 0, "hesitated": 1, None: 2, "easy": 3}
SUGGEST_DAYS = 7
PROMPT_WORDS = 60
PROMPT_MAX = 3000
WEB = "https://claude.ai/new?q="
APP = "claude://claude.ai/new?q="


class SwitchedOff(Exception):
    """The learner switched the test off in the Labo."""


class NotFound(Exception):
    pass


def is_on(user: User) -> bool:
    return events.flags_of(user)[FEATURE]


def _scene(slug: str) -> content.Scene:
    scene = content.content().by_slug(slug)
    if scene is None:
        raise NotFound(slug)
    return scene


def _practice(db: Session, user: User, slug: str | None = None) -> list[ScenePractice]:
    q = select(ScenePractice).where(ScenePractice.user_id == user.id)
    if slug is not None:
        q = q.where(ScenePractice.scene == slug)
    return list(db.scalars(q))


def _stories(db: Session, slugs: list[str], lang: str) -> list[dict]:
    if not slugs:
        return []
    found = {s.slug: s for s in db.scalars(select(Story).where(Story.slug.in_(slugs)))}
    return [{"slug": s, "title": pick(found[s].title_fr, found[s].title_en, lang)} for s in slugs if s in found]


def _summary(db: Session, scene: content.Scene, rows: list[ScenePractice], lang: str) -> dict:
    ids = {t.id for t in scene.tasks}
    mine = [r for r in rows if r.scene == scene.slug and r.task in ids]
    return {
        "slug": scene.slug,
        "icon": scene.icon,
        "jp": scene.jp,
        "title": pick(scene.title_fr, scene.title_en, lang),
        "place": pick(scene.place_fr, scene.place_en, lang),
        "tasks": len(scene.tasks),
        "done": len(mine),
        "stuck": sum(r.rating == "stuck" for r in mine),
        "stories": _stories(db, scene.stories, lang),
    }


def suggestion(db: Session, user: User, rows: list[ScenePractice], now: datetime, lang: str,
               since: datetime | None = None) -> dict | None:
    """A scene whose story was read since `since` (default: the last 7 days), and not practised since that reading."""
    if since is None:
        since = now - timedelta(days=SUGGEST_DAYS)
    by_story: dict[str, content.Scene] = {}
    for scene in content.content().scenes:
        for s in scene.stories:
            by_story.setdefault(s, scene)
    reads = db.execute(
        select(Story.slug, Story.title_fr, Story.title_en, StoryRead.finished_at)
        .join(StoryRead, StoryRead.story_id == Story.id)
        .where(StoryRead.user_id == user.id, StoryRead.finished_at >= since)
        .order_by(StoryRead.finished_at.desc())
    ).all()
    last = {}
    for r in rows:
        at = srs.as_utc(r.updated_at)
        last[r.scene] = max(last.get(r.scene, at), at)
    for slug, title_fr, title_en, finished_at in reads:
        scene = by_story.get(slug)
        if scene is None:
            continue
        practised = last.get(scene.slug)
        if practised is not None and practised >= srs.as_utc(finished_at):
            continue
        return {"scene": scene.slug, "title": pick(scene.title_fr, scene.title_en, lang),
                "story_slug": slug, "story_title": pick(title_fr, title_en, lang)}
    return None


def overview(db: Session, user: User, now: datetime, lang: str = FR) -> dict:
    rows = _practice(db, user)
    return {
        "on": is_on(user),
        "scenes": [_summary(db, s, rows, lang) for s in content.content().scenes],
        "suggestion": suggestion(db, user, rows, now, lang) if is_on(user) else None,
    }


def _tokens(tokens) -> list[dict]:
    return [t.model_dump(exclude_none=True) for t in tokens]


def detail(db: Session, user: User, slug: str, lang: str = FR) -> dict:
    """The scene with its tasks, the hard ones first: "stuck", then "hesitated", then never done, then easy."""
    scene = _scene(slug)
    rows = _practice(db, user, slug)
    last = {r.task: r for r in rows}
    words = {i.slug: i for i in db.scalars(
        select(Item).where(Item.slug.in_({w for t in scene.tasks for w in t.words})))}
    items = []
    for task in scene.tasks:
        row = last.get(task.id)
        items.append({
            "id": task.id,
            "prompt": pick(task.prompt_fr, task.prompt_en, lang),
            "cue": {"segments": _tokens(task.cue.segments), "translation": pick(task.cue.fr, task.cue.en, lang)}
            if task.cue else None,
            "answers": [_tokens(a) for a in task.answers],
            "distractors": _tokens(task.distractors),
            "words": [{"slug": w.slug, "jp": w.jp, "reading": w.reading,
                       "meaning_fr": pick(w.meaning_fr, w.meaning_en, lang)}
                      for w in (words.get(s) for s in task.words) if w is not None],
            "note": pick(task.note_fr, task.note_en, lang),
            "last": row.rating if row else None,
            "tries": row.tries if row else 0,
        })
    position = {t.id: n for n, t in enumerate(scene.tasks)}
    items.sort(key=lambda t: (ORDER[t["last"]], position[t["id"]]))
    return {
        **_summary(db, scene, rows, lang),
        "on": is_on(user),
        "role": pick(scene.role_fr, scene.role_en, lang),
        "tip": pick(scene.tip_fr, scene.tip_en, lang),
        "items": items,
    }


def rate(db: Session, user: User, slug: str, task_id: str, rating: str, correct: bool | None, mode: str,
         now: datetime) -> dict:
    """Keep the learner's last self-rating of a task. Raises SwitchedOff, NotFound."""
    if not is_on(user):
        raise SwitchedOff()
    scene = _scene(slug)
    if all(t.id != task_id for t in scene.tasks):
        raise NotFound(task_id)
    row = db.scalar(select(ScenePractice).where(
        ScenePractice.user_id == user.id, ScenePractice.scene == slug, ScenePractice.task == task_id))
    if row is None:
        row = ScenePractice(user_id=user.id, scene=slug, task=task_id, tries=0)
        db.add(row)
    row.rating, row.correct, row.mode, row.updated_at = rating, correct, mode, now
    row.tries = (row.tries or 0) + 1
    # Counts and choices only, never what the learner typed.
    events.add_event(db, user, "scene_rate", now, feature=FEATURE,
                     props={"scene": slug, "rating": rating, "mode": mode, "correct": correct})
    db.commit()
    return {"task": task_id, "rating": rating, "tries": row.tries}


# ---------------------------------------------------------------- the text for Claude

LEVELS = {
    FR: {"pre_n5": "avant le N5", "N5": "N5", "N4": "N4", "N3": "N3"},
    EN: {"pre_n5": "below N5", "N5": "N5", "N4": "N4", "N3": "N3"},
}


def level_of(db: Session, user: User, lang: str = FR) -> str:
    """The latest JLPT estimate, as a range; else a beginner aiming at N5."""
    attempt = db.scalar(
        select(JlptAttempt)
        .where(JlptAttempt.user_id == user.id, JlptAttempt.finished_at.is_not(None))
        .order_by(JlptAttempt.finished_at.desc(), JlptAttempt.id.desc())
    )
    overall = ((attempt.result or {}).get("overall") or {}) if attempt else {}
    names = LEVELS[lang if lang == EN else FR]
    low, high = names.get(overall.get("low")), names.get(overall.get("high"))
    if low and high:
        if low == high:
            return f"JLPT {low} (estimation Akane)" if lang != EN else f"JLPT {low} (Akane's estimate)"
        return (f"JLPT entre {low} et {high} (estimation Akane)" if lang != EN
                else f"JLPT between {low} and {high} (Akane's estimate)")
    return "débutant, vers le N5" if lang != EN else "beginner, working towards N5"


def known_words(db: Session, user: User, limit: int = PROMPT_WORDS) -> list[str]:
    """Up to `limit` of the learner's words: retained ones first, then the most stable ones on the way."""
    rows = db.execute(
        select(Item.id, Item.jp, Item.reading, Card.stability, Card.verified)
        .join(Card, Card.item_id == Item.id)
        .where(Card.user_id == user.id, Item.kind == "word", Card.stability.is_not(None))
    ).all()
    best: dict[int, tuple] = {}
    for item_id, jp, reading, stability, verified in rows:
        solid = bool(verified) and stability >= srs.SOLID_DAYS
        key = (solid, stability)
        if item_id not in best or key > best[item_id][0]:
            best[item_id] = (key, jp, reading)
    ranked = sorted(best.values(), key=lambda v: v[0], reverse=True)[:limit]
    return [jp if jp == reading else f"{jp}({reading})" for _, jp, reading in ranked]


TEXT = {
    FR: {
        "intro": "Joue une petite scène avec moi pour que je m'entraîne à parler japonais.",
        "scene": "Scène : {title}. Le décor (le « tu » du décor, c'est moi) : {place}",
        "role": "Tu joues {role}. Ce que je veux réussir à dire :",
        "level": "Mon niveau : {level}.",
        "words": "Mots que je connais : {words}.",
        "nowords": "Je connais encore peu de mots.",
        "rules": [
            "Règles :",
            "- Parle en japonais simple et poli (です/ます), niveau N5, avec mes mots autant que possible ; "
            "mets la lecture en hiragana entre parenthèses après chaque kanji.",
            "- Une seule réplique à la fois, puis attends ma réponse.",
            "- Si j'écris en français ou si je bloque, donne un indice (un mot, un début de phrase), pas la réponse.",
            "- Si je fais une faute, reprends ma phrase correctement et naturellement dans ta réplique, "
            "puis ajoute une note très courte en français.",
            "- Jamais de longues explications.",
            "- À la fin (ou si j'écris « fin »), fais un tableau : ma phrase, une meilleure formulation, une note ; "
            "puis donne 3 mots à ajouter à Akane.",
        ],
        "start": "Commence par la première réplique, en japonais.",
    },
    EN: {
        "intro": "Play a short scene with me so I can practise speaking Japanese.",
        "scene": "Scene: {title}. The setting (the 'you' in it is me): {place}",
        "role": "You play {role}. What I want to manage to say:",
        "level": "My level: {level}.",
        "words": "Words I know: {words}.",
        "nowords": "I know only a few words so far.",
        "rules": [
            "Rules:",
            "- Speak simple, polite Japanese (です/ます), N5 level, using my words as much as possible; "
            "put the hiragana reading in brackets after each kanji.",
            "- One line at a time, then wait for my answer.",
            "- If I write in English or get stuck, give a hint (a word, the start of a sentence), not the answer.",
            "- If I make a mistake, say my sentence back correctly and naturally in your reply, "
            "then add a very short note in English.",
            "- Never give long explanations.",
            "- At the end (or if I write \"end\"), make a table: my sentence, a better phrasing, a note; "
            "then give 3 words to add to Akane.",
        ],
        "start": "Start with the first line, in Japanese.",
    },
}


def prompt_for(db: Session, user: User, slug: str, lang: str = FR) -> dict:
    """The role-play text, in the learner's language: the scene, its tasks, the level and the learner's words.
    Nothing else about the learner (no name, no account). Raises NotFound."""
    scene = _scene(slug)
    lang = EN if lang == EN else FR
    text = TEXT[lang]
    level = level_of(db, user, lang)
    words = known_words(db, user)

    def build(words: list[str]) -> str:
        lines = [
            text["intro"],
            text["scene"].format(title=pick(scene.title_fr, scene.title_en, lang),
                                 place=pick(scene.place_fr, scene.place_en, lang)),
            text["role"].format(role=pick(scene.role_fr, scene.role_en, lang)),
            *[f"{n}. {pick(t.prompt_fr, t.prompt_en, lang)}" for n, t in enumerate(scene.tasks, 1)],
            text["level"].format(level=level),
            text["words"].format(words=", ".join(words)) if words else text["nowords"],
            "",
            *text["rules"],
            "",
            text["start"],
        ]
        return "\n".join(lines)

    prompt = build(words)
    while len(prompt) > PROMPT_MAX and words:
        words = words[:-5]
        prompt = build(words)
    encoded = quote(prompt, safe="")
    return {"prompt": prompt, "web_url": WEB + encoded, "app_url": APP + encoded, "level": level,
            "words": len(words)}
