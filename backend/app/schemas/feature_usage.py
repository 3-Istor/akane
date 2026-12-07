from pydantic import BaseModel


class FeatureUse(BaseModel):
    id: str
    days: int  # Paris days used in the window
    last: str | None  # ISO day of the last use in the last 180 days
    ever: bool


class FeaturesOut(BaseModel):
    window: int
    features: list[FeatureUse]


class UserFeatures(BaseModel):
    id: int
    name: str
    features: list[FeatureUse]


class AdminFeaturesOut(BaseModel):
    window: int
    users: list[UserFeatures]


class PerfMetric(BaseModel):
    metric: str
    path: str | None
    n: int
    p50: int | None
    p75: int | None
    p95: int | None


class PerfDay(BaseModel):
    day: str
    metric: str
    p75: int | None


class PerfOut(BaseModel):
    window: int
    metrics: list[PerfMetric]
    days: list[PerfDay]
