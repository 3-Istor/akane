"""GET /api/home: everything Home shows on its first load, in one request (one trip through the SSO and the tunnel
instead of four waves: me, stats, profile, session, then vigil and suggestions, then the night plan and the scene).

Each part is what its own endpoint answers (GET /api/me, /api/profile, /api/night-plan, /api/vigil, /api/suggestions,
the scene suggestion of /api/scenes, POST /api/session/start), so the other screens keep theirs. Parts a screen
would not show are null: the session while the placement test waits, the night plan for a learner nobody chose,
the scene with `speaking` off, the vigil and "Et maintenant ?" before the day's session is done."""
from datetime import datetime

from sqlalchemy.orm import Session

from app.models import User
from app.services import achievements, calendrier, cosmetics, days, kana_path, night, retained, scenes, suggestions, vigil
from app.services import profile as profiles
from app.services import session as sessions
from app.services.language import FR
from app.services.users import me_out

VERSION = 2  # 2: `calendar` (le calendrier d'Akane). Bumped when the shape changes: the app keeps the last answer on the device under it


def _profile(db: Session, user: User, lang: str) -> dict:
    """The corner avatar: the profile without its catalogue, the bandana's colour resolved here."""
    p = profiles.get_profile(db, user, lang)
    bandana = cosmetics.find("bandana", p.bandana)
    return {
        "nickname": p.nickname,
        "display_name": p.display_name,
        "character": p.character,
        "bandana": p.bandana,
        "bandana_hex": bandana.get("hex") if bandana is not None else None,
        "accessory": p.accessory,
        "background": p.background,
    }


def _session(db: Session, user: User, now: datetime, lang: str) -> dict:
    """What the session button says (counts and the story), from the same start as the Session screen: today's
    new cards are created once, whichever asks first."""
    out = sessions.start_session(db, user, now, lang)
    cards = out.due + out.new
    # Counted by `is_new`, not by list: once created, today's new cards come back among the due ones (a reload,
    # a second tab, the Session screen), and they are still new words, not reviews.
    return {
        "reviews": sum(1 for c in cards if c.kind != "reading" and not c.is_new),
        "readings": sum(1 for c in cards if c.kind == "reading"),
        "fresh": sum(1 for c in cards if c.kind != "reading" and c.is_new),
        "story": out.story,
        "completed_today": out.completed_today,
    }


def home(db: Session, user: User, now: datetime, lang: str = FR, *, placement_later: bool = False,
         dojo_audio: bool = False) -> dict:
    me = me_out(user, db)
    # Seals earned by past progress are caught up here as with GET /api/profile, and said once.
    unlocked = achievements.unlock(db, user, now, achievements.ON_CATCH_UP, lang=lang)
    kept = retained.counts(db, user)
    # The session waits for the placement test (or "Plus tard"), so known words are not introduced as new first.
    session = _session(db, user, now, lang) if (user.placement_done or placement_later) else None
    done = bool(session and session["completed_today"])
    return {
        "v": VERSION,
        "user": user.id,  # the app keeps the last answer on the device per learner
        "day": days.today(now).isoformat(),
        "me": me,
        "profile": _profile(db, user, lang),
        "unlocked": unlocked,
        "retained": {"words": kept.words, "readings": kept.readings, "words_on_way": kept.words_on_way},
        "week": sessions.week_out(db, user, now),
        "session": session,
        "night": night.status(db, user, now, lang) if user.ai_plan else None,
        "scene": scenes.suggestion(db, user, scenes._practice(db, user), now, lang)
        if scenes.is_on(user) else None,
        "vigil": vigil.status(db, user, now, lang) if done else None,
        # Débutants: le chemin des kana, for a learner on it only (None for anyone who reads kana).
        "kana": kana_path.home_part(db, user, now),
        "next": suggestions.suggest(db, user, now, lang, dojo_audio=dojo_audio)["items"] if done else None,
        # Le calendrier d'Akane: the sekki, kō and event of the Paris day (no query: the file is read once).
        "calendar": calendrier.today(user, now, lang),
    }
