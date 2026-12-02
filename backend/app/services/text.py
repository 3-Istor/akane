"""Plain text written by learners and read by others: what it may hold once stored."""
import re

# Control characters other than the line feed and the tab; also the bidi overrides and isolates,
# which could make a name or a message read backwards.
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f‪-‮⁦-⁩]")
# Looks like an e-mail address: never shown to the other learners.
EMAIL = re.compile(r"\S+@\S+")


def clean(text: str) -> str:
    """Plain text as it is stored: no control characters, at most one blank line in a row, trimmed."""
    text = CONTROL.sub("", (text or "").replace("\r\n", "\n").replace("\r", "\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def one_line(text: str | None) -> str:
    """A name: no control characters, no line breaks or tabs, spaces collapsed."""
    return " ".join(CONTROL.sub("", text or "").split())


def without_address(name: str | None) -> str:
    """An account name with anything from an "@" on removed ("brian@corp.fr" -> "brian")."""
    return one_line((name or "").split("@", 1)[0])
