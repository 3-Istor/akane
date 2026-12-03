from typing import Literal

from pydantic import BaseModel


class SuggestionOut(BaseModel):
    id: str  # stable: the i18n key of its sentence and button (next.<id>.*), or try_<feature>
    kind: Literal["useful", "discover"]
    feature: str  # the Labo feature it belongs to (lab.<feature>.line for a discover one)
    href: str  # a hash route of the app
    vars: dict[str, str | int]  # content only: words, titles, counts


class SuggestionsOut(BaseModel):
    done: bool  # the day's session is done; before that, no suggestion
    items: list[SuggestionOut]
