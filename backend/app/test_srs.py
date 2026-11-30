from datetime import datetime, timedelta, timezone

import pytest

from app.models import Card
from app.services import srs

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


def test_good_pushes_due_later_than_again():
    card = srs.new_card(1, 1, NOW)
    p = srs.preview_intervals(card, NOW)
    assert p[3] > p[1]


def test_again_comes_back_within_a_day():
    card = srs.new_card(1, 1, NOW)
    assert srs.preview_intervals(card, NOW)[1] < 86400
    srs.apply_review(card, 1, NOW)
    assert srs.as_utc(card.due) - NOW < timedelta(days=1)


def test_verified_only_after_good_or_easy():
    card = srs.new_card(1, 1, NOW)
    srs.apply_review(card, 2, NOW)
    assert card.verified is False
    log = srs.apply_review(card, 3, NOW)
    assert card.verified is True
    assert log.rating == 3 and log.user_id == 1
    assert log.stability_after == card.stability and log.due_after == card.due


def test_invalid_rating():
    card = srs.new_card(1, 1, NOW)
    with pytest.raises(ValueError):
        srs.apply_review(card, 5, NOW)


def test_is_solid_needs_verified_and_21_days():
    c = Card(stability=30, verified=False)
    assert srs.is_solid(c) is False
    assert srs.is_solid(Card(stability=21, verified=True)) is True
    assert srs.is_solid(Card(stability=20.9, verified=True)) is False
    assert srs.is_solid(Card(stability=None, verified=True)) is False


def test_preview_does_not_mutate():
    card = srs.new_card(1, 1, NOW)
    before = (card.state, card.step, card.stability, card.difficulty, card.due, card.last_review)
    srs.preview_intervals(card, NOW)
    assert before == (card.state, card.step, card.stability, card.difficulty, card.due, card.last_review)


def test_naive_datetimes_from_sqlite_are_handled():
    card = srs.new_card(1, 1, NOW)
    srs.apply_review(card, 3, NOW)
    card.due = card.due.replace(tzinfo=None)
    card.last_review = card.last_review.replace(tzinfo=None)
    assert srs.preview_intervals(card, NOW)[3] > 0
