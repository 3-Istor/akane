"""The adaptive test's math: Rasch, EAP, item choice, stop rule, level bands."""
import random
from collections import Counter
from dataclasses import dataclass

import pytest

from app.services import jlpt_cat as cat


@dataclass(frozen=True)
class It:
    id: str
    b: float
    section: str


def fake_bank(per_section=40):
    out = []
    for s in ("vocab", "grammar", "reading"):
        for n in range(per_section):
            out.append(It(f"{s}-{n}", -3 + 5 * n / (per_section - 1), s))
    return out


def test_probability_is_one_half_when_ability_equals_difficulty():
    assert cat.p_correct(0.3, 0.3) == pytest.approx(0.5)
    assert cat.p_correct(1, 0) > 0.7
    assert cat.information(0, 0) == pytest.approx(0.25)
    assert cat.information(2, 0) < cat.information(0.5, 0)


def test_without_answers_the_estimate_is_the_prior():
    theta, se = cat.eap([])
    assert theta == pytest.approx(cat.PRIOR_MEAN, abs=0.01)
    assert se == pytest.approx(cat.PRIOR_SD, abs=0.02)


def test_right_answers_move_the_estimate_up_and_wrong_ones_down():
    items = [-2.0, -1.5, -1.0, -0.5, 0.0, 0.5]
    up, _ = cat.eap([(b, True) for b in items])
    down, _ = cat.eap([(b, False) for b in items])
    mixed, _ = cat.eap([(b, b < -0.7) for b in items])
    assert down < cat.PRIOR_MEAN < up
    assert down < mixed < up


def test_more_answers_shrink_the_standard_error():
    few = [(b, b < -1) for b in (-2, -1.5, -0.5, 0)]
    many = few * 6
    assert cat.eap(many)[1] < cat.eap(few)[1] < cat.PRIOR_SD


def test_one_more_right_answer_never_lowers_the_estimate():
    base = [(-1.0, True), (-0.5, False), (0.0, False)]
    assert cat.eap(base + [(0.5, True)])[0] > cat.eap(base)[0]
    assert cat.eap(base + [(0.5, False)])[0] < cat.eap(base)[0]


def test_a_simulated_learner_is_found_near_their_true_level():
    bank = fake_bank()
    for true_theta in (-2.0, -0.7, 0.8):
        rng = random.Random(7)
        state = cat.TestState(seed=11)
        while not cat.should_stop(state.responses):
            item = cat.next_item(bank, state)
            correct = rng.random() < cat.p_correct(true_theta, item.b)
            state.record(item, correct)
        theta, se = cat.eap([(b, c) for _, b, c in state.responses])
        assert abs(theta - true_theta) < 2.5 * se, (true_theta, theta, se)
        assert cat.MIN_ITEMS <= len(state.responses) <= cat.MAX_ITEMS


def test_stop_rule_needs_the_minimum_and_stops_at_the_maximum():
    precise = [("vocab", 0.0, i % 2 == 0) for i in range(cat.MIN_ITEMS - 1)]
    assert not cat.should_stop(precise)
    full = [("vocab", -1.0, i % 2 == 0) for i in range(cat.MAX_ITEMS)]
    assert cat.should_stop(full)
    # At the minimum, it stops once the standard error is small enough or the report is settled.
    at_min = [("vocab", -1.0, i % 2 == 0) for i in range(cat.MIN_ITEMS)]
    pairs = [(b, c) for _, b, c in at_min]
    assert cat.should_stop(at_min) == (cat.eap(pairs)[1] < cat.SE_STOP or cat.settled(pairs))


def test_settled_means_the_next_answers_would_not_change_the_report():
    # Everything right on N5 items, nothing right on N3 ones: "N5 solid, N3 not yet" whatever comes next.
    clear = [(-2.0, True)] * 13 + [(0.7, False)] * 12
    assert cat.settled(clear)
    # 9 right out of 25 on N4 items: the range starts just at N5, one more wrong answer moves it down.
    edge = [(-0.7, True)] * 9 + [(-0.7, False)] * 16
    assert not cat.settled(edge)
    theta = cat.eap(edge)[0]
    assert any(cat.reported(edge + [(theta, c)] * k) != cat.reported(edge) for c in (True, False) for k in (1, 2, 3))


def _imagined(responses, askable, correct, k=cat.SETTLED_LOOKAHEAD):
    """The k answers `settled` imagines after `responses`, all right or all wrong, one by one."""
    out = []
    hyp, left = [r if len(r) == 3 else ("vocab", *r) for r in responses], list(askable)
    for _ in range(k):
        section, b = cat._imagined_item(hyp, cat.eap([(x, y) for _, x, y in hyp])[0], left)
        left.remove((section, b))
        hyp = hyp + [(section, b, correct)]
        out.append(list(hyp))
    return out


def _overall(responses):
    return cat.reported([(r[-2], r[-1]) for r in responses])


def test_at_the_ends_of_the_bank_the_next_answers_are_imagined_on_items_that_exist():
    """A beginner below the easiest items, a learner above the hardest: answers imagined at the estimate itself (items
    the bank does not have) do not move it as the items the test would really ask do."""
    secs = ("vocab", "grammar", "reading")
    easiest = [(s, b) for s in secs for b in (-2.5, -2.4, -2.3)]
    # 4 right out of 25 on N4-ish items: the estimate is near -3.0, below anything askable.
    low = [(-1.5, i < 4) for i in range(25)]
    assert cat.eap(low)[0] < -2.9
    assert cat.settled(low)  # imagined at -3.0: nothing would change
    assert not cat.settled(low, askable=easiest)  # three right answers on the bank's easiest items would
    assert any(_overall(h) != cat.reported(low) for h in _imagined(low, easiest, True))
    # 21 right out of 25 on items at b = 1.0: the estimate is near 2.3, the hardest items stop at 1.2.
    hardest = [(s, b) for s in secs for b in (1.0, 1.1, 1.2)]
    high = [(1.0, i < 21) for i in range(25)]
    assert cat.eap(high)[0] > 2.2
    assert cat.settled(high)
    assert not cat.settled(high, askable=hardest)
    # The item imagined is the askable one nearest the estimate, in the section the test would pick.
    assert cat._imagined_item([("vocab", -1.5, False)], -3.0, easiest) == ("grammar", -2.5)
    assert cat._imagined_item([("vocab", 1.0, True)], 2.3, hardest) == ("grammar", 1.2)
    assert cat._imagined_item([("vocab", 1.0, True)], 2.3, None) == ("grammar", 2.3)


def test_settled_protects_each_section_range_too():
    # N5 items: vocabulary and grammar all right, reading 2 out of 8. Three more answers would not move the overall
    # report, but would move a section's.
    responses = [("vocab", -2.0, True)] * 9 + [("grammar", -2.0, True)] * 8 + [("reading", -2.0, i < 2) for i in range(8)]
    askable = [(s, -2.5 + 0.1 * j) for s in ("vocab", "grammar", "reading") for j in range(38)]
    assert not cat.settled(responses, askable=askable)
    hyps = _imagined(responses, askable, True) + _imagined(responses, askable, False)
    assert all(_overall(h) == _overall(responses) for h in hyps)
    assert any(cat.section_reports(h) != cat.section_reports(responses) for h in hyps)
    # A section below MIN_SECTION_ITEMS shows no result: nothing to protect.
    assert cat.section_reports([("vocab", -2.0, True)] * 3)[0] is None


def test_should_stop_passes_the_askable_items_on():
    low = [("vocab", -1.5, i < 4) for i in range(25)]
    easiest = [(s, b) for s in ("vocab", "grammar", "reading") for b in (-2.5, -2.4, -2.3)]
    assert cat.should_stop(low)
    assert not cat.should_stop(low, askable=easiest)
    state = cat.TestState(seed=1)
    bank = fake_bank(5)
    state.record(bank[0], True)
    assert cat.askable_items(bank, state) == [(i.section, i.b) for i in bank[1:]]


def _simulate(bank, theta, seed, guess=False):
    """A full 30-item test of a simulated learner (the items asked do not depend on the stop rule)."""
    rng = random.Random(seed)
    state = cat.TestState(seed=seed)
    while len(state.items) < cat.MAX_ITEMS:
        item = cat.next_item(bank, state)
        p = cat.p_correct(theta, item.b)
        if guess and rng.random() < 0.7:  # a guess among four choices rather than "Je ne sais pas"
            p = 0.25 + 0.75 * p
        state.record(item, rng.random() < p)
    return state


def test_simulated_tests_mostly_end_early_and_report_what_30_items_would():
    """The real bank, learners from below N5 to N3, with and without guessing: the typical length and how often the
    report at the stop (overall, and of each section) is the one 30 items would give. The old rule (SE < 0.40 only)
    gave a mean of about 28 and 30 items for more than a quarter of the tests. Protecting the overall report only
    (answers imagined at the estimate): mean 26.0, the same overall report 93 % of the time, the same section reports
    only 54 %. Protecting the sections too, on the items really askable: mean about 27.3, overall 93 %, sections
    about 70 %."""
    from app.content.jlpt import bank

    real = bank()
    lengths, beginners, same, same_sections = [], [], 0, 0
    for guess in (False, True):
        for theta in (-3.5, -2.5, -1.5, -0.7, 0.0, 0.7, 1.5):
            for seed in range(8):
                state = _simulate(real, theta, seed * 31 + int(theta * 10) + 1000 * guess, guess)
                responses = state.responses

                def stop(k):
                    asked = cat.TestState(seed=0, items=state.items[:k])
                    return cat.should_stop(responses[:k], cat.askable_items(real, asked))

                n = next(k for k in range(cat.MIN_ITEMS, cat.MAX_ITEMS + 1) if stop(k))
                lengths.append(n)
                if theta == -3.5:
                    beginners.append(n)
                pairs = [(b, c) for _, b, c in responses]
                same += cat.reported(pairs[:n]) == cat.reported(pairs)
                same_sections += cat.section_reports(responses[:n]) == cat.section_reports(responses)
    mean = sum(lengths) / len(lengths)
    counts = Counter(lengths)
    assert mean <= 27.6, (mean, counts)
    assert counts[cat.MIN_ITEMS] + counts[cat.MIN_ITEMS + 1] >= 0.35 * len(lengths), counts
    assert counts[cat.MAX_ITEMS] <= 0.22 * len(lengths), counts
    assert sum(beginners) / len(beginners) <= 28.5, beginners
    assert same >= 0.85 * len(lengths), same / len(lengths)
    assert same_sections >= 0.65 * len(lengths), same_sections / len(lengths)


def test_the_first_item_is_an_easy_one():
    first = cat.next_item(fake_bank(), cat.TestState(seed=1))
    assert first.b < -1.5


def test_sections_are_balanced_so_each_gets_a_result():
    bank = fake_bank()
    state = cat.TestState(seed=3)
    for n in range(cat.MIN_ITEMS):
        item = cat.next_item(bank, state)
        state.record(item, n % 3 != 0)
    counts = Counter(s for s, _, _ in state.responses)
    assert all(counts[s] >= cat.MIN_SECTION_ITEMS for s in cat.SHARES)
    assert counts["vocab"] >= counts["grammar"] >= counts["reading"]


def test_no_item_is_asked_twice_and_exposure_is_spread():
    bank = fake_bank()
    firsts, all_seen = Counter(), Counter()
    runs = 200
    for seed in range(runs):
        state = cat.TestState(seed=seed)
        for n in range(10):
            item = cat.next_item(bank, state)
            assert item.id not in {i for i, *_ in state.items}
            state.record(item, n % 2 == 0)
        firsts[state.items[0][0]] += 1
        all_seen.update(i for i, *_ in state.items)
    assert len(firsts) >= 3
    assert max(firsts.values()) < 0.5 * runs
    assert max(all_seen.values()) < 0.8 * runs


def test_items_of_the_last_test_are_avoided_while_others_remain():
    bank = fake_bank()
    avoid = {i.id for i in bank if i.section == "vocab" and i.b < -1}
    state = cat.TestState(seed=5, avoid=frozenset(avoid))
    assert cat.next_item(bank, state).id not in avoid


def test_the_same_seed_and_answers_give_the_same_test():
    bank = fake_bank()

    def run(seed):
        state = cat.TestState(seed=seed)
        for n in range(8):
            state.record(cat.next_item(bank, state), n % 2 == 0)
        return [i for i, *_ in state.items]

    assert run(42) == run(42)


def test_level_status_from_the_posterior():
    strong = [(b, True) for b in (-2.5, -2, -1.5, -1, -0.5, -0.2, 0.0, 0.2)] * 3
    summary = cat.summarize(strong)
    assert summary["levels"]["N5"]["status"] == "solid"
    weak = [(b, False) for b in (-2.5, -2, -1.5, -1)] * 4
    summary = cat.summarize(weak)
    assert summary["levels"]["N4"]["status"] == "not_yet"
    assert summary["levels"]["N3"]["status"] == "not_yet"


def test_the_summary_gives_a_band_and_never_measures_n2():
    responses = [(b, b < -0.7) for b in (-2.4, -2.0, -1.6, -1.2, -0.9, -0.6, -0.3, 0.0, 0.4)] * 3
    s = cat.summarize(responses)
    assert s["n"] == len(responses)
    assert s["low"] in cat.BANDS and s["high"] in cat.BANDS
    assert cat.BANDS.index(s["low"]) <= cat.BANDS.index(s["reached"]) <= cat.BANDS.index(s["high"])
    assert "N2" not in s["levels"]
    assert s["levels"]["N5"]["p"] >= s["levels"]["N4"]["p"] >= s["levels"]["N3"]["p"]


def test_reached_level_follows_the_cuts():
    assert cat.reached(-2.5) == "pre_n5"
    assert cat.reached(-1.0) == "N5"
    assert cat.reached(0.0) == "N4"
    assert cat.reached(1.0) == "N3"
    assert cat.reached(3.0) == "N3"  # the bank stops at N3: never more


def test_a_section_with_too_few_answers_has_no_result():
    assert cat.section_summary([(-1.0, True)] * 3) is None
    assert cat.section_summary([(-1.0, True)] * 4) is not None


def test_drill_target_aims_at_about_seventy_percent():
    assert cat.p_correct(0.0, cat.drill_target(0.0)) == pytest.approx(0.7, abs=0.01)


def test_the_status_words_never_contradict_the_range():
    # Seed 1 and up to 30 answers: with theta +- 1.645 se, about 4 % of these cases said
    # "N4 solide" next to a range "de N5 à ...". The range now comes from the posterior.
    rng = random.Random(1)
    order = cat.BANDS
    for _ in range(400):
        n = rng.choice([4, 5, 8, 12, 25, 30])
        true = rng.uniform(-4, 3)
        pairs = [(b, rng.random() < cat.p_correct(true, b)) for b in (rng.uniform(-2.8, 1.4) for _ in range(n))]
        s = cat.summarize(pairs)
        assert s["lo"] <= s["theta"] <= s["hi"]
        for level, info in s["levels"].items():
            low, at, high = order.index(s["low"]), order.index(level), order.index(s["high"])
            if info["status"] == "solid":
                assert low >= at, (s, level)
            elif info["status"] == "not_yet":
                assert high < at, (s, level)
            else:
                assert low < at <= high, (s, level)
