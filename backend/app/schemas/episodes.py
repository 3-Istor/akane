from pydantic import BaseModel, Field


class ChoiceIn(BaseModel):
    """An answer to an episode's choice: the option's id. `attempt` is accepted from older clients and ignored: the
    server counts the tries itself (the right option is told after two wrong ones, lib/choice.js's rule)."""
    answer: str = Field(min_length=1, max_length=40, pattern=r"^[a-z0-9-]+$")
    attempt: int = Field(default=1, ge=1, le=20)
