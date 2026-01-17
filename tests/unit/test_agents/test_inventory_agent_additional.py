import pytest
from unittest.mock import AsyncMock, MagicMock

from src.agents.inventory_agent import InventoryAgent


@pytest.mark.asyncio
async def test_check_inventory_with_plugin_shortage():
    agent = InventoryAgent()

    # Mock plugin response: one item available less than needed
    plugin = MagicMock()
    plugin.check_stock = AsyncMock(
        return_value={
            "items": [
                {"component_id": "COMP-001", "quantity_available": 1},
            ]
        }
    )

    agent.inventory_plugin = plugin

    components = [{"component_id": "COMP-001", "quantity": 3}]

    res = await agent.check_inventory(components)

    assert res["status"] == "success"
    assert "shortages" in res
    assert len(res["shortages"]) == 1
    assert res["shortages"][0]["component_id"] == "COMP-001"
    assert res["recommendations"][0]["action"] == "reorder"


@pytest.mark.asyncio
async def test_reserve_items_with_plugin_success():
    agent = InventoryAgent()

    plugin = MagicMock()
    plugin.reserve_items = AsyncMock(return_value={"success": True, "reserved": 2})

    agent.inventory_plugin = plugin

    items = [{"component_id": "COMP-002", "quantity": 2}]

    res = await agent.reserve_items(items, order_id="ORDER-1")

    assert res["success"] is True
    assert res.get("reserved") == 2


@pytest.mark.asyncio
async def test_check_multiple_batches_aggregates_results():
    agent = InventoryAgent()

    # Patch check_inventory to return deterministic results
    async def fake_check(batch):
        return {"status": "success", "inventory_status": {"items": []}}

    agent.check_inventory = AsyncMock(side_effect=fake_check)

    batches = [
        [{"component_id": "C1", "quantity": 1}],
        [{"component_id": "C2", "quantity": 1}],
    ]

    results = await agent.check_multiple_batches(batches)

    assert isinstance(results, list)
    assert len(results) == 2
    for r in results:
        assert r["status"] == "success"
