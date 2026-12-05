"""Les quartiers du sanctuaire: the input of the map's focus (the map itself is computed by app/services/map.py)."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class FocusIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    district: str = Field(min_length=1, max_length=40)
    kind: Literal["discover", "revive"]
    tier: int | None = Field(default=None, ge=1, le=3)
