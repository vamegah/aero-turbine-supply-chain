import pytest
from decimal import Decimal
from uuid import UUID

from src.data_models.bom_model import (
    BOMComponentStatus,
    ComponentAvailability,
)


def test_component_availability_status_enum():
    assert BOMComponentStatus.AVAILABLE == "available"
    assert BOMComponentStatus.NOT_AVAILABLE == "not_available"
    assert BOMComponentStatus.NEEDS_ALTERNATIVE == "needs_alternative"
    assert BOMComponentStatus.DISCONTINUED == "discontinued"
    assert BOMComponentStatus.PARTIAL_AVAILABLE == "partial_available"


def test_component_availability_status_field_accepts_enum():
    ca = ComponentAvailability(
        part_number="PN123",
        required_quantity=10,
        available_quantity=5,
        status=BOMComponentStatus.PARTIAL_AVAILABLE,
        lead_time_days=7,
        alternative_part_numbers=["ALT1"],
        warehouses=["WH1"],
        unit_cost=100.0,
        total_cost=0.0,
    )
    assert ca.status == BOMComponentStatus.PARTIAL_AVAILABLE


def test_component_availability_status_field_accepts_string():
    ca = ComponentAvailability(
        part_number="PN456",
        required_quantity=20,
        available_quantity=0,
        status="not_available",
        lead_time_days=14,
        alternative_part_numbers=[],
        warehouses=[],
        unit_cost=50.0,
        total_cost=0.0,
    )
    assert ca.status == BOMComponentStatus.NOT_AVAILABLE


def test_component_availability_invalid_status_raises():
    with pytest.raises(ValueError):
        ComponentAvailability(
            part_number="PN789",
            required_quantity=5,
            available_quantity=5,
            status="invalid_status",
            lead_time_days=5,
            alternative_part_numbers=[],
            warehouses=[],
            unit_cost=10.0,
            total_cost=0.0,
        )
