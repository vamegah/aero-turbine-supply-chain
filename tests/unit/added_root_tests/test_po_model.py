import pytest
from datetime import datetime, timedelta, timezone
from src.data_models.po_model import POItem


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "promised_date, now_offset, expected",
    [
        # Promised date in the past (should be overdue)
        (datetime.now(timezone.utc) - timedelta(days=1), 0, True),
        # Promised date in the future (not overdue)
        (datetime.now(timezone.utc) + timedelta(days=1), 0, False),
        # Promised date is None (not overdue)
        (None, 0, False),
    ],
)
async def test_is_overdue_with_aware_dates(promised_date, now_offset, expected):
    item = POItem(
        line_number=1,
        part_number="PN123",
        description="Test Part",
        quantity_ordered=10,
        unit_price=1,
        promised_delivery_date=promised_date,
    )
    assert item.is_overdue == expected


@pytest.mark.asyncio
async def test_is_overdue_with_naive_datetime(monkeypatch):
    # Naive datetime in the past
    naive_past = datetime.now() - timedelta(days=2)
    item = POItem(
        line_number=1,
        part_number="PN456",
        description="Test Part",
        quantity_ordered=5,
        unit_price=2,
        promised_delivery_date=naive_past,
    )
    assert item.is_overdue is True

    # Naive datetime in the future
    naive_future = datetime.now() + timedelta(days=2)
    item.promised_delivery_date = naive_future
    assert item.is_overdue is False


@pytest.mark.asyncio
async def test_is_overdue_edge_case_now_equals_promised():
    now = datetime.now(timezone.utc)
    item = POItem(
        line_number=1,
        part_number="PN789",
        description="Test Part",
        quantity_ordered=1,
        unit_price=3,
        promised_delivery_date=now,
    )
    # Should not be overdue if now == promised_delivery_date
    assert item.is_overdue is False
