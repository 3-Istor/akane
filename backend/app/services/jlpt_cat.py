"""The adaptive JLPT test's math: Rasch model, EAP estimate, item choice, stop rule, bands.

Pure functions, no database: `services/jlpt.py` rebuilds a TestState from the stored answers.
Choices and their reasons: docs/superpowers/specs/2026-12-02-jlpt-design.md.
"""
import math
import random
from dataclasses import dataclass, field

# Prior on ability (logits): most learners of Akane sit around N5.
PRIOR_MEAN = -1.5
PRIOR_SD = 1.5
# Four prior standard deviations on each side of the prior mean.
GRID = tuple(-7.5 + 0.05 * i for i in range(241))

START_THETA = -2.2  # the first item is an easy N5 one
TOP_K = 5  # "randomesque" exposure control: pick among the 5 most informative items
MIN_ITEMS = 25
MAX_ITEMS = 30
SE_STOP = 0.40
# Past MIN_ITEMS the test also stops once what it reports is settled: the range and every status word, overall and of
# each section, would stay the same even if the next SETTLED_LOOKAHEAD answers (on the items the test would ask) were
# all right, or all wrong. SE_STOP alone sits at Rasch's bound
# (an item gives at most 0.25 of information, so 25 items on target give SE >= 0.387) and a learner below the bank's
# easiest items (b = -2.5) never reaches it: about every test ran to 30. Simulated (test_jlpt_cat.py): mean length
# 27.3 (25 or 26 items for about 40 % of the tests, 30 for about 20 %), the overall report the one a 30-item test
# gives about 93 % of the time, every section's about 70 % (54 % when only the overall report was protected).
SETTLED_LOOKAHEAD = 3
SHARES = {"vocab": 0.40, "grammar": 0.35, "reading": 0.25}
MIN_SECTION_ITEMS = 4

# A level is reached when the learner would get about half of its items right.
CUTS = {"N5": -2.0, "N4": -0.7, "N3": 0.7}
CEILING = 2.0  # N2: the bank stops at N3, so it is never estimated
BANDS = ("pre_n5", "N5", "N4", "N3")
# Matched to the 90 % range shown: "solid" only when the whole range is above the cut,
# "not yet" when it is all below; otherwise "in progress". So the words never contradict the range.
SOLID_P = 0.95
NOT_YET_P = 0.05
DRILL_SUCCESS = 0.7


def p_correct(theta: float, b: float) -> float:
    return 1.0 / (1.0 + math.exp(-(theta - b)))


def information(theta: float, b: float) -> float:
    p = p_correct(theta, b)
    return p * (1 - p)


def _posterior(pairs, mean=PRIOR_MEAN, sd=PRIOR_SD) -> list[float]:
    logs = []
    for t in GRID:
        lp = -0.5 * ((t - mean) / sd) ** 2
        for b, correct in pairs:
            p = p_correct(t, b)
            lp += math.log(p if correct else 1 - p)
        logs.append(lp)
    top = max(logs)
    weights = [math.exp(x - top) for x in logs]
    total = sum(weights)
    return [w / total for w in weights]


def eap(pairs) -> tuple[float, float]:
    """Expected a posteriori ability and its posterior standard deviation.
    pairs: [(b, correct)]."""
    post = _posterior(list(pairs))
    theta = sum(t * w for t, w in zip(GRID, post))
    var = sum((t - theta) ** 2 * w for t, w in zip(GRID, post))
    return theta, math.sqrt(var)


def prob_above(pairs, cut: float) -> float:
    post = _posterior(list(pairs))
    return sum(w for t, w in zip(GRID, post) if t >= cut)


def reached(theta: float) -> str:
    level = "pre_n5"
    for name, cut in CUTS.items():
        if theta >= cut:
            level = name
    return level


def status_of(p: float) -> str:
    if p >= SOLID_P:
        return "solid"
    if p <= NOT_YET_P:
        return "not_yet"
    return "in_progress"


def _range90(post) -> tuple[float, float]:
    """Ends of the central 90 % posterior interval, read on the grid.
    low: first point with more than 5 % of the mass at or below it; high: first point with
    at least 95 %. So P(theta >= cut) >= 95 % exactly when low >= cut, and <= 5 % exactly
    when high < cut: the status words and the range come from the same posterior."""
    cum, low, high = 0.0, None, GRID[-1]
    for t, w in zip(GRID, post):
        cum += w
        if low is None and cum > NOT_YET_P:
            low = t
        if cum >= SOLID_P:
            high = t
            break
    return (GRID[0] if low is None else low), high


def summarize(pairs) -> dict:
    """Estimate with its uncertainty: never one precise score."""
    pairs = list(pairs)
    post = _posterior(pairs)
    theta = sum(t * w for t, w in zip(GRID, post))
    se = math.sqrt(sum((t - theta) ** 2 * w for t, w in zip(GRID, post)))
    lo, hi = _range90(post)
    above = lambda cut: sum(w for t, w in zip(GRID, post) if t >= cut)  # noqa: E731
    levels = {}
    for name, cut in CUTS.items():
        p = above(cut)
        levels[name] = {"p": round(p, 3), "status": status_of(p)}
    return {
        "theta": round(theta, 3),
        "se": round(se, 3),
        "lo": round(lo, 3),
        "hi": round(hi, 3),
        "n": len(pairs),
        "reached": reached(theta),
        # The 90 % range from the posterior itself (not theta +- 1.645 se, which is not always
        # symmetric with few answers and could then disagree with the status words).
        "low": reached(lo),
        "high": reached(hi),
        "beyond": above(CEILING) >= 0.5,
        "levels": levels,
    }


def section_summary(pairs) -> dict | None:
    pairs = list(pairs)
    return summarize(pairs) if len(pairs) >= MIN_SECTION_ITEMS else None


def drill_target(theta: float) -> float:
    """Difficulty at which the learner succeeds about 70 % of the time."""
    return theta - math.log(DRILL_SUCCESS / (1 - DRILL_SUCCESS))


@dataclass
class TestState:
    """One test in progress. items: [(id, section, b, correct)] in the order asked."""

    seed: int
    avoid: frozenset = frozenset()
    items: list = field(default_factory=list)

    @property
    def responses(self) -> list[tuple[str, float, bool]]:
        return [(s, b, c) for _, s, b, c in self.items]

    def record(self, item, correct: bool) -> None:
        self.items.append((item.id, item.section, item.b, bool(correct)))


def reported(pairs) -> tuple:
    """What the result screen says: the range's two ends and the status word of each level."""
    s = summarize(pairs)
    return s["low"], s["high"], s["beyond"], tuple(v["status"] for v in s["levels"].values())


def section_reports(responses) -> tuple:
    """What the result screen says of each section (None below MIN_SECTION_ITEMS answers), in SHARES order."""
    out = []
    for section in SHARES:
        pairs = [(b, c) for s, b, c in responses if s == section]
        out.append(reported(pairs) if len(pairs) >= MIN_SECTION_ITEMS else None)
    return tuple(out)


def _imagined_item(responses, theta: float, askable: list) -> tuple:
    """The (section, b) the test would most likely ask next: in the section next_item picks, the askable item nearest
    the estimate (the most informative); without any left there, the nearest of the others; with no bank given, an
    item at the estimate itself."""
    section = next_section(responses)
    if not askable:
        return section, theta
    pool = [a for a in askable if a[0] == section] or askable
    return min(pool, key=lambda a: (abs(a[1] - theta), a[1]))


def settled(responses, lookahead: int = SETTLED_LOOKAHEAD, askable=None) -> bool:
    """True when 1 to `lookahead` more answers, all right or all wrong, would leave the report unchanged: the overall
    range and status words, and those of each section. The answers are imagined on the items the test would ask:
    `askable` lists the (section, b) of the bank's items not asked yet, so at the ends of the bank (a beginner below
    its easiest items, a learner above its hardest) they are those items, not items at the estimate that do not
    exist. Without `askable`, items at the estimate. Plain (b, correct) pairs are read as one section."""
    responses = [r if len(r) == 3 else (next(iter(SHARES)), r[0], r[1]) for r in responses]
    now = (reported([(b, c) for _, b, c in responses]), section_reports(responses))
    for correct in (True, False):
        hyp = list(responses)
        left = list(askable) if askable is not None else None
        for _ in range(lookahead):
            theta = eap([(b, c) for _, b, c in hyp])[0]
            section, b = _imagined_item(hyp, theta, left)
            if left:
                left.remove((section, b))
            hyp.append((section, b, correct))
            if (reported([(b, c) for _, b, c in hyp]), section_reports(hyp)) != now:
                return False
    return True


def askable_items(bank, state: TestState) -> list[tuple[str, float]]:
    """The (section, b) of the bank's items this test has not asked yet: what `settled` imagines the next answers on."""
    used = {i for i, *_ in state.items}
    return [(i.section, i.b) for i in bank if i.id not in used]


def should_stop(responses, askable=None) -> bool:
    """`askable`: the (section, b) of the bank's items not asked yet (see settled)."""
    n = len(responses)
    if n >= MAX_ITEMS:
        return True
    if n < MIN_ITEMS:
        return False
    pairs = [(b, c) for _, b, c in responses]
    return eap(pairs)[1] < SE_STOP or settled(responses, askable=askable)


def next_section(responses) -> str:
    n = len(responses)
    counts = {s: 0 for s in SHARES}
    for s, _, _ in responses:
        counts[s] = counts.get(s, 0) + 1
    return max(SHARES, key=lambda s: SHARES[s] * (n + 1) - counts[s])


def next_item(bank, state: TestState):
    """The next item: in the section most behind its share, among the TOP_K most
    informative at the current estimate, drawn with a seeded generator; items of the
    previous test are avoided while others remain. None when the bank is used up."""
    responses = state.responses
    n = len(responses)
    theta = START_THETA if n == 0 else eap([(b, c) for _, b, c in responses])[0]
    used = {i for i, *_ in state.items}
    fresh = [i for i in bank if i.id not in used]
    if not fresh:
        return None
    section = next_section(responses)
    pools = (
        [i for i in fresh if i.section == section and i.id not in state.avoid],
        [i for i in fresh if i.section == section],
        [i for i in fresh if i.id not in state.avoid],
        fresh,
    )
    pool = next(p for p in pools if p)
    ranked = sorted(pool, key=lambda i: (-information(theta, i.b), i.id))[:TOP_K]
    rng = random.Random(state.seed * 1009 + n)
    return rng.choice(ranked)
