import pytest
from datetime import datetime, UTC, timedelta
from src.data_models.schemas import TimestampMixin


def test_set_updated_at_now_sets_current_utc(monkeypatch):
    # Patch datetime.now to return a fixed value
    fixed_time = datetime(2024, 6, 1, 12, 0, 0, tzinfo=UTC)
    monkeypatch.setattr(
        "src.data_models.schemas.datetime",
        type("dt", (), {"now": staticmethod(lambda tz=None: fixed_time), "UTC": UTC}),
    )
    result = TimestampMixin.set_updated_at_now(None)
    assert result == fixed_time
    assert result.tzinfo == UTC


def test_set_updated_at_now_ignores_input_value(monkeypatch):
    # Patch datetime.now to return a fixed value
    fixed_time = datetime(2024, 6, 1, 15, 30, 0, tzinfo=UTC)
    monkeypatch.setattr(
        "src.data_models.schemas.datetime",
        type("dt", (), {"now": staticmethod(lambda tz=None: fixed_time), "UTC": UTC}),
    )
    old_time = datetime(2020, 1, 1, 0, 0, 0, tzinfo=UTC)
    result = TimestampMixin.set_updated_at_now(old_time)
    assert result == fixed_time
    assert result != old_time


def test_set_updated_at_now_returns_type_datetime(monkeypatch):
    monkeypatch.setattr(
        "src.data_models.schemas.datetime",
        type(
            "dt",
            (),
            {
                "now": staticmethod(
                    lambda tz=None: datetime(2024, 6, 1, 18, 0, 0, tzinfo=UTC)
                ),
                "UTC": UTC,
            },
        ),
    )
    result = TimestampMixin.set_updated_at_now(None)
    assert isinstance(result, datetime)
    assert result.tzinfo == UTC
