"""Les épisodes (Labo flag `episodes`): the lore told as small paper theatre plays, one arc per real season, a new
episode a week at most, begun once the day's session is done, replayed whenever one likes. Nothing here touches the
reviews: the episodes only read which words have a meaning card (an episode waits until 90 % of its words have one)
and the reading cards for the furigana that fade. Design: docs/superpowers/specs/2026-12-06-episodes-design.md.

States of an episode for a learner, in an arc's order:
  done      finished (replay)
  seen      begun, not finished (go on)
  open      a new episode one may begin now
  wait      the next new one, with why it waits: `session` (today's session first), `week` (on: the Paris day it
            opens), `previous` (the one before is not finished), `words` (missing: up to three words to meet first),
            `date` (on: its day in the season), `season` (its arc's season is over or not come)
  later     further on: neither its title nor its story are told yet
"""
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.content import episodes as content
from app.content import monde as world
from app.models import Card, EpisodeView, Item, User
from app.services import days, events, srs
from app.services.language import pick, segments
from app.services.reading_aids import fade_level
from app.services.session import completed_on

FEATURE = "episodes"
COVERAGE = 0.9  # share of an episode's words with a meaning card begun, for a new one to open (starters apart)
EVERY = 7  # Paris days between two new episodes begun
SHOW_ANSWER_AFTER = 2  # wrong tries before the right answer is given (lib/choice.js's rule)
MISSING_SHOWN = 3


class SwitchedOff(Exception):
    pass


class NotFound(Exception):
    pass


class NotYet(Exception):
    """A new episode that cannot be begun now (its reason in the message)."""


def is_on(user: User) -> bool:
    return events.flags_of(user)[FEATURE]


def _guard(user: User) -> None:
    if not is_on(user):
        raise SwitchedOff()


def season(today: date) -> str:
    m = today.month
    return "printemps" if 3 <= m <= 5 else "ete" if 6 <= m <= 8 else "automne" if 9 <= m <= 11 else "hiver"


def _in_season_key(d: date, season_id: str) -> tuple[int, int]:
    """(months since the season began, day): orders the days of a season that runs over the new year."""
    return ((d.month - content.SEASON_START[season_id]) % 12, d.day)


def _opened_by_date(ep: content.Episode, arc: content.Arc, today: date) -> bool:
    if not ep.opens:
        return True
    opens = date(2024, int(ep.opens[:2]), int(ep.opens[3:]))
    return _in_season_key(today, arc.season) >= _in_season_key(opens, arc.season)


def _views(db: Session, user: User) -> dict[str, EpisodeView]:
    return {v.episode_id: v for v in db.scalars(select(EpisodeView).where(EpisodeView.user_id == user.id))}


def _meaning_begun(db: Session, user: User, slugs: set[str], now: datetime) -> set[str]:
    if not slugs:
        return set()
    rows = db.execute(
        select(Item.slug).join(Card, Card.item_id == Item.id)
        .where(Card.user_id == user.id, Card.kind == srs.MEANING, Item.slug.in_(slugs), Card.introduced_at <= now)
    ).all()
    return {slug for (slug,) in rows}


class _Ctx:
    def __init__(self, db: Session, user: User, now: datetime):
        self.db, self.user, self.now = db, user, now
        self.today = days.today(now)
        self.views = _views(db, user)
        self._done: bool | None = None
        self._begun: set[str] | None = None

    def session_done(self) -> bool:
        if self._done is None:
            self._done = completed_on(self.db, self.user, self.today)
        return self._done

    def begun_words(self, slugs: set[str]) -> set[str]:
        """The words with a meaning card begun, among every episode's words (one query for the whole list)."""
        if self._begun is None:
            every = {w for ep in content.content().episodes.values() for w in ep.known_words()}
            self._begun = _meaning_begun(self.db, self.user, every, self.now)
        return self._begun & slugs

    def next_week(self) -> date | None:
        """The Paris day a new episode may be begun again (None: now)."""
        starts = [days.today(srs.as_utc(v.started_at)) for v in self.views.values()]
        if not starts:
            return None
        day = max(starts) + timedelta(days=EVERY)
        return day if day > self.today else None


def missing_words(ctx: _Ctx, ep: content.Episode) -> list[str]:
    words = set(ep.known_words())
    if ep.starter or not words:
        return []
    begun = ctx.begun_words(words)
    if len(begun) >= COVERAGE * len(words):
        return []
    return [w for w in ep.known_words() if w not in begun]


def _wait(ctx: _Ctx, lib: content.Library, arc: content.Arc, ep: content.Episode) -> dict | None:
    """Why a new episode cannot be begun now, or None when it can. The reasons in the order they are said."""
    prev = lib.previous(ep)
    if prev is not None and (ctx.views.get(prev.id) is None or ctx.views[prev.id].finished_at is None):
        return {"reason": "previous"}
    if arc.season != season(ctx.today):
        return {"reason": "season"}
    if not _opened_by_date(ep, arc, ctx.today):
        on = date(ctx.today.year, int(ep.opens[:2]), int(ep.opens[3:]))
        return {"reason": "date", "on": (on if on >= ctx.today else on.replace(year=on.year + 1)).isoformat()}
    week = ctx.next_week()
    if week is not None:
        return {"reason": "week", "on": week.isoformat()}
    missing = missing_words(ctx, ep)
    if missing:
        return {"reason": "words", "missing": missing}
    if not ctx.session_done():
        return {"reason": "session"}
    return None


def _status(ctx: _Ctx, lib: content.Library, arc: content.Arc, ep: content.Episode) -> dict:
    view = ctx.views.get(ep.id)
    if view is not None:
        return {"status": "done" if view.finished_at else "seen"}
    wait = _wait(ctx, lib, arc, ep)
    return {"status": "open"} if wait is None else {"status": "wait", "wait": wait}


def _words_jp(slugs: list[str], db: Session) -> list[str]:
    rows = dict(db.execute(select(Item.slug, Item.jp).where(Item.slug.in_(slugs))).all()) if slugs else {}
    return [rows.get(s, s) for s in slugs]


def listing(db: Session, user: User, now: datetime, lang: str) -> dict:
    """Every arc with its episodes and their state; only the first new one of an arc is named, the later ones are
    `later`. An arc out of season that was never begun is not listed."""
    _guard(user)
    lib = content.content()
    ctx = _Ctx(db, user, now)
    arcs = []
    for arc in lib.arcs:
        eps, named_new = [], False
        for i, ep_id in enumerate(arc.episodes, 1):
            ep = lib.episodes[ep_id]
            if named_new and ep_id not in ctx.views:
                eps.append({"id": ep_id, "n": i, "status": "later"})
                continue
            st = _status(ctx, lib, arc, ep)
            if st["status"] in ("open", "wait"):
                named_new = True
                if st.get("wait", {}).get("reason") == "words":
                    st["wait"]["missing"] = _words_jp(st["wait"]["missing"][:MISSING_SHOWN], db)
            view = ctx.views.get(ep_id)
            eps.append({
                "id": ep_id, "n": i, **st,
                "title_jp": ep.title_jp, "title_reading": ep.title_reading,
                "title_fr": pick(ep.title_fr, ep.title_en, lang), "summary_fr": pick(ep.summary_fr, ep.summary_en, lang),
                "plays": view.plays if view else 0,
            })
        begun = any(e in ctx.views for e in arc.episodes)
        if arc.season != season(ctx.today) and not begun:
            continue
        arcs.append({"id": arc.id, "season": arc.season, "title_jp": arc.title_jp, "title_reading": arc.title_reading,
                     "title_fr": pick(arc.title_fr, arc.title_en, lang), "line_fr": pick(arc.line_fr, arc.line_en, lang),
                     "episodes": eps})
    return {"arcs": arcs, "session_done": ctx.session_done()}


def new_episode(db: Session, user: User, now: datetime) -> dict | None:
    """The new episode one may begin now ({id, title_jp}), for "Et maintenant ?", else None."""
    if not is_on(user):
        return None
    lib = content.content()
    ctx = _Ctx(db, user, now)
    for arc in lib.arcs:
        for ep_id in arc.episodes:
            if ep_id in ctx.views:
                continue
            if _wait(ctx, lib, arc, lib.episodes[ep_id]) is None:
                return {"id": ep_id, "title_jp": lib.episodes[ep_id].title_jp}
            break
    return None


# ---------------------------------------------------------------- one episode, localized


def _find(ep_id: str) -> tuple[content.Library, content.Arc, content.Episode]:
    lib = content.content()
    ep = lib.episodes.get(ep_id)
    if ep is None:
        raise NotFound()
    return lib, lib.arc(ep.arc), ep


def _seg(raw, lang: str) -> list:
    return segments([s.model_dump(exclude_none=True) for s in raw], lang)


def _line(line: world.Line, lang: str) -> dict:
    out = {"who": line.who, "seg": _seg(line.seg, lang), "fr": pick(line.fr, line.en, lang)}
    if line.pose:
        out["pose"] = line.pose
    text = world.spoken(line)
    npc = world.content().npcs.get(line.who)
    if text and not world.is_punct(text) and npc is not None:
        out["audio"] = f"{line.who}/{world.audio_key(line.who, npc.voice, text)}"
    return out


def _art(art_id: str) -> dict:
    meta = world.content().art.get(art_id) or {}
    return {"w": meta.get("w", 0), "h": meta.get("h", 0), "anchor": meta.get("anchor", [0, 0]),
            "seasonal": bool(meta.get("seasonal")), "lights": meta.get("lights") or []}


def _scene(scene: content.Scene, lang: str) -> dict:
    props = []
    for p in scene.decor.props:
        item = {"id": p.id, "art": p.art, "x": p.x, "z": p.z, "scale": p.scale, "flip": p.flip, "lit": p.lit,
                **_art(p.art)}
        if p.name:
            item["name"] = {"seg": _seg(p.name.seg, lang), "fr": pick(p.name.fr, p.name.en, lang)}
        props.append(item)
    beats = []
    for b in scene.beats:
        beat: dict = {}
        if b.id:
            beat["id"] = b.id
        if b.stage:
            beat["stage"] = [m.model_dump(exclude_none=True) for m in b.stage]
        if b.line:
            beat["line"] = _line(b.line, lang)
        if b.choose:
            beat["choose"] = {
                "prompt": _line(b.choose.prompt, lang) if b.choose.prompt else None,
                # Never the right option nor the replies: the server judges (POST .../choices/{beat}).
                "options": [{"id": o.id, "seg": _seg(o.seg, lang), "fr": pick(o.fr, o.en, lang)} for o in b.choose.options],
            }
        beats.append(beat)
    decor = scene.decor
    return {"id": scene.id, "caption": pick(scene.caption_fr, scene.caption_en, lang),
            "decor": {"time": decor.time, "season": decor.season, "weather": decor.weather, "ground": decor.ground,
                      "props": props},
            "cast": [a.model_dump() for a in scene.cast], "beats": beats}


def _fade(db: Session, user: User, ep: content.Episode) -> dict[str, str]:
    """Furigana that fade (the story rule, flag `furigana_fade`): only the reading card counts."""
    if not events.flags_of(user)["furigana_fade"]:
        return {}
    slugs = {s.s for s in ep.segments() if s.s}
    if not slugs:
        return {}
    rows = db.execute(select(Item.slug, Card).join(Card, Card.item_id == Item.id)
                      .where(Card.user_id == user.id, Card.kind == srs.READING, Item.slug.in_(slugs))).all()
    return {slug: level for slug, card in rows if (level := fade_level(card))}


def _cast(ep: content.Episode, lang: str) -> dict:
    npcs = world.content().npcs
    who = {a.who for s in ep.scenes for a in s.cast}
    who |= {m.who for s in ep.scenes for b in s.beats for m in b.stage if m.who}
    who |= {line.who for line in ep.lines()}
    out = {}
    for w in sorted(who):
        n = npcs[w]
        meta = world.content().art.get(n.art) or {}
        out[w] = {"name_jp": n.name_jp, "name_fr": pick(n.name_fr, n.name_en, lang), "art": n.art,
                  "w": meta.get("w", 40), "h": meta.get("h", 48), "anchor": meta.get("anchor", [20, 46]),
                  "parts": meta.get("parts") or {}, "voice": n.voice.speaker if n.voice else None}
    return out


def episode(db: Session, user: User, now: datetime, ep_id: str, lang: str) -> dict:
    _guard(user)
    lib, arc, ep = _find(ep_id)
    ctx = _Ctx(db, user, now)
    st = _status(ctx, lib, arc, ep)
    if st["status"] == "wait" and st["wait"]["reason"] != "session":
        # Its text is not told before its time (a new one waiting only for today's session may be read: begun later).
        raise NotYet(st["wait"]["reason"])
    nxt = None
    i = arc.episodes.index(ep.id)
    if i + 1 < len(arc.episodes):
        n_ep = lib.episodes[arc.episodes[i + 1]]
        n_st = _status(ctx, lib, arc, n_ep) if ep.id in ctx.views else {"status": "wait", "wait": {"reason": "previous"}}
        nxt = {"id": n_ep.id, "n": i + 2, **n_st}
        if nxt.get("wait", {}).get("reason") == "words":
            nxt["wait"]["missing"] = _words_jp(nxt["wait"]["missing"][:MISSING_SHOWN], db)
    return {
        "id": ep.id, "n": lib.number(ep), "arc": {"id": arc.id, "title_jp": arc.title_jp,
                                                  "title_fr": pick(arc.title_fr, arc.title_en, lang)},
        "title_jp": ep.title_jp, "title_reading": ep.title_reading, "title_fr": pick(ep.title_fr, ep.title_en, lang),
        "summary_fr": pick(ep.summary_fr, ep.summary_en, lang), **st,
        "quest": ep.quest, "cast": _cast(ep, lang), "scenes": [_scene(s, lang) for s in ep.scenes],
        "fade": _fade(db, user, ep), "next": nxt,
    }


# ---------------------------------------------------------------- writes


def start(db: Session, user: User, now: datetime, ep_id: str) -> dict:
    """Begin an episode, or play it again. A new one needs its turn (see `_wait`), today's session included."""
    _guard(user)
    lib, arc, ep = _find(ep_id)
    view = db.scalar(select(EpisodeView).where(EpisodeView.user_id == user.id, EpisodeView.episode_id == ep.id)
                     .with_for_update())
    if view is None:
        wait = _wait(_Ctx(db, user, now), lib, arc, ep)
        if wait is not None:
            raise NotYet(wait["reason"])
        view = EpisodeView(user_id=user.id, episode_id=ep.id, started_at=now, plays=1)
        db.add(view)
        events.add_event(db, user, "episode_start", now, feature=FEATURE, props={"episode": ep.id})
    else:
        view.plays = (view.plays or 0) + 1
        events.add_event(db, user, "episode_start", now, feature=FEATURE, props={"episode": ep.id, "replay": True})
    db.commit()
    return {"id": ep.id, "plays": view.plays, "finished": view.finished_at is not None}


def _view(db: Session, user: User, ep_id: str) -> EpisodeView:
    view = db.scalar(select(EpisodeView).where(EpisodeView.user_id == user.id, EpisodeView.episode_id == ep_id))
    if view is None:
        raise NotYet("begin the episode first")
    return view


def choose(db: Session, user: User, now: datetime, ep_id: str, beat_id: str, answer: str, attempt: int,
           lang: str) -> dict:
    """{ok, reply, answer?}: the option's reply; the right option's id once wrong twice (attempt counts the tries)."""
    _guard(user)
    _, _, ep = _find(ep_id)
    _view(db, user, ep.id)
    choice = ep.choice(beat_id)
    if choice is None:
        raise NotFound()
    option = next((o for o in choice.options if o.id == answer), None)
    if option is None:
        raise ValueError(f"unknown option {answer!r}")
    out = {"ok": option.ok, "reply": [_line(x, lang) for x in option.reply]}
    if not option.ok and attempt >= SHOW_ANSWER_AFTER:
        out["answer"] = next(o.id for o in choice.options if o.ok)
    events.add_event(db, user, "episode_choice", now, feature=FEATURE,
                     props={"episode": ep.id, "beat": beat_id, "ok": option.ok})
    db.commit()
    return out


def finish(db: Session, user: User, now: datetime, ep_id: str) -> dict:
    _guard(user)
    _, _, ep = _find(ep_id)
    view = _view(db, user, ep.id)
    first = view.finished_at is None
    if first:
        view.finished_at = now
        events.add_event(db, user, "episode_finish", now, feature=FEATURE, props={"episode": ep.id})
    db.commit()
    return {"id": ep.id, "first": first}
