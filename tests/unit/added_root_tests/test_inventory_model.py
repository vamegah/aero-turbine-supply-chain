import pytest
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from src.data_models.inventory_model import (
    ReorderRecommendation,
    ReorderUrgency,
    ReorderType,
)


def make_recommendation(
    urgency=ReorderUrgency.CRITICAL,
    recommended_quantity=100,
    primary_supplier_id="SUP123",
    recommended_order_date=None,
    expected_delivery_date=None,
    production_impact=None,
):
    now = datetime.now(timezone.utc)
    recommended_order_date = recommended_order_date or now
    expected_delivery_date = expected_delivery_date or (now + timedelta(days=5))
    return ReorderRecommendation(
        part_number="PN-001",
        current_stock=10,
        min_stock_level=5,
        max_stock_level=200,
        ideal_stock_level=100,
        recommended_quantity=recommended_quantity,
        reorder_point_breach=-5,
        days_of_supply=0 if urgency == ReorderUrgency.CRITICAL else 10,
        urgency=urgency,
        reorder_type=ReorderType.REGULAR,
        priority_score=90,
        unit_cost=5.0,
        total_reorder_cost=500.0,
        carrying_cost_per_unit=1.0,
        stockout_cost_risk=100.0,
        lead_time_days=5,
        recommended_order_date=recommended_order_date,
        expected_delivery_date=expected_delivery_date,
        safety_stock_days=7,
        primary_supplier_id=primary_supplier_id,
        alternative_supplier_ids=["SUP456"],
        supplier_availability=True,
        reason="Test reason",
        consumption_rate=2.0,
        seasonality_factor=1.0,
        confidence_score=0.9,
        criticality_level="high",
        production_impact=production_impact,
        customer_impact=None,
        generated_by_agent="inventory_agent",
        generated_at=now,
        assumptions=[],
    )


@pytest.mark.parametrize(
    "urgency,needs_immediate_action,expected_actions",
    [
        (
            ReorderUrgency.CRITICAL,
            True,
            ["Place emergency order immediately", "Notify production planning"],
        ),
        (ReorderUrgency.HIGH, False, ["Expedite purchase order"]),
        (ReorderUrgency.MEDIUM, False, ["Include in weekly procurement cycle"]),
        (ReorderUrgency.LOW, False, ["Monitor stock levels"]),
        (ReorderUrgency.MONITOR, False, ["Monitor stock levels"]),
    ],
)
def test_get_action_plan_various_urgencies(
    urgency, needs_immediate_action, expected_actions
):
    rec = make_recommendation(urgency=urgency)
    # Patch needs_immediate_action if needed
    if needs_immediate_action:
        rec.days_of_supply = 0
    plan = rec.get_action_plan()
    actions = [a["action"] for a in plan["actions"]]
    for expected in expected_actions:
        assert expected in actions
    # Always includes order and update actions
    assert any("Order" in a for a in actions)
    assert "Update inventory management system" in actions


def test_get_action_plan_expected_outcome_and_risk():
    rec = make_recommendation(
        expected_delivery_date=datetime(2024, 7, 1, tzinfo=timezone.utc),
        production_impact="Major disruption",
    )
    plan = rec.get_action_plan()
    assert plan["expected_outcome"] == "Stock replenished by 2024-07-01"
    assert plan["risk_if_not_acted"] == "Major disruption"


def test_get_action_plan_supplier_and_order_timeline():
    rec = make_recommendation(
        primary_supplier_id="SUP789",
        recommended_order_date=datetime(2024, 6, 30, tzinfo=timezone.utc),
    )
    plan = rec.get_action_plan()
    order_action = f"Order {rec.recommended_quantity} units from SUP789"
    order_timeline = "By 2024-06-30"
    actions = plan["actions"]
    assert any(
        a["action"] == order_action and a["timeline"] == order_timeline for a in actions
    )


def test_get_action_plan_recommendation_id_and_part_number():
    rec = make_recommendation()
    plan = rec.get_action_plan()
    assert plan["recommendation_id"] == str(rec.recommendation_id)
    assert plan["part_number"] == rec.part_number
    assert plan["urgency"] == rec.urgency.value


def test_get_action_plan_expected_outcome_empty_if_no_delivery_date():
    rec = make_recommendation(expected_delivery_date=None)
    plan = rec.get_action_plan()
    assert plan["expected_outcome"] == ""
