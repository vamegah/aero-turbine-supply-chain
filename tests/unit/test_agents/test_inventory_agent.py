"""
Unit tests for Inventory Agent
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.agents.inventory_agent import InventoryAgent
from tests.fixtures.test_data import SAMPLE_INVENTORY


class TestInventoryAgent:
    """Test suite for InventoryAgent"""

    @pytest.fixture
    def inventory_agent(self, mock_semantic_kernel):
        """Create InventoryAgent instance."""
        agent = InventoryAgent(name="InventoryChecker", kernel=mock_semantic_kernel)

        # Mock inventory plugin
        agent.inventory_plugin = MagicMock()
        agent.inventory_plugin.check_stock = AsyncMock(return_value=SAMPLE_INVENTORY)
        agent.inventory_plugin.reserve_items = AsyncMock(return_value={"success": True})

        return agent

    @pytest.mark.asyncio
    async def test_check_inventory_success(self, inventory_agent):
        """Test successful inventory check."""
        components = [
            {"component_id": "COMP-001", "quantity": 10},
            {"component_id": "COMP-002", "quantity": 50},
        ]

        result = await inventory_agent.check_inventory(components)

        # Verify plugin was called
        inventory_agent.inventory_plugin.check_stock.assert_called_once()

        # Verify result structure
        assert "inventory_status" in result
        assert "shortages" in result
        assert "recommendations" in result
        assert result["status"] == "success"

    @pytest.mark.asyncio
    async def test_check_inventory_with_shortages(self, inventory_agent):
        """Test inventory check with shortages."""
        # Mock insufficient stock
        mock_inventory = {
            "items": [
                {
                    "component_id": "COMP-001",
                    "quantity_available": 5,
                    "quantity_reserved": 0,
                }
            ]
        }
        inventory_agent.inventory_plugin.check_stock = AsyncMock(
            return_value=mock_inventory
        )

        components = [{"component_id": "COMP-001", "quantity": 10}]

        result = await inventory_agent.check_inventory(components)

        assert len(result["shortages"]) > 0
        assert result["shortages"][0]["component_id"] == "COMP-001"
        assert result["shortages"][0]["deficit"] == 5

    @pytest.mark.asyncio
    async def test_reserve_items(self, inventory_agent):
        """Test item reservation."""
        items_to_reserve = [
            {"component_id": "COMP-001", "quantity": 10},
            {"component_id": "COMP-002", "quantity": 50},
        ]

        result = await inventory_agent.reserve_items(
            items=items_to_reserve, order_id="ORD-001"
        )

        inventory_agent.inventory_plugin.reserve_items.assert_called_once()
        assert result["success"]

    @pytest.mark.asyncio
    async def test_calculate_lead_time(self, inventory_agent):
        """Test lead time calculation."""
        inventory_status = {
            "items": [
                {
                    "component_id": "COMP-001",
                    "lead_time_days": 14,
                    "quantity_available": 5,
                },
                {
                    "component_id": "COMP-002",
                    "lead_time_days": 7,
                    "quantity_available": 100,
                },
            ]
        }

        lead_time = inventory_agent._calculate_lead_time(inventory_status)

        assert lead_time["max_lead_time_days"] == 14
        assert lead_time["critical_path"] == ["COMP-001"]

    @pytest.mark.asyncio
    async def test_parallel_inventory_checks(self, inventory_agent):
        """Test parallel execution of inventory checks."""
        # Create multiple component batches
        component_batches = [
            [{"component_id": f"COMP-{i:03d}", "quantity": 10}] for i in range(1, 6)
        ]

        results = await inventory_agent.check_multiple_batches(component_batches)

        assert len(results) == 5
        for result in results:
            assert result["status"] == "success"

            @pytest.mark.parametrize(
                "item_id,reorder_point,expected",
                [
                    ("BOLT-123", 10, 240),  # Fasteners/high demand
                    ("NUT-456", 5, 120),
                    ("RIVET-789", 2, 48),
                    ("WASHER-001", 3, 72),
                    ("GASKET-ABC", 4, 72),  # Seals/moderate-high demand
                    ("O-RING-XYZ", 6, 108),
                    ("SEAL-555", 7, 126),
                    ("IN-718-PLATE", 8, 96),  # Alloys/moderate demand
                    ("TI-6AL-4V-BAR", 9, 108),
                    ("HA-230-ROD", 10, 120),
                    ("SENSOR-TEMP", 11, 88),  # Electronics/lower demand
                    ("CONTROL-UNIT", 12, 96),
                    ("CERAMIC-COAT", 13, 130),  # Coatings/lower demand
                    ("THERMAL-SHIELD", 14, 140),
                    ("CORROSION-PROTECT", 15, 150),
                    ("GENERIC-PART", 16, 192),  # Default
                ],
            )
            def test_estimate_annual_demand(
                item_id, reorder_point, expected, inventory_agent
            ):
                result = inventory_agent._estimate_annual_demand(item_id, reorder_point)
                assert result == expected

                @pytest.mark.parametrize(
                    "item_id,reorder_point,expected",
                    [
                        ("BOLT-123", 10, 240),  # Fasteners/high demand
                        ("NUT-456", 5, 120),
                        ("RIVET-789", 2, 48),
                        ("WASHER-001", 3, 72),
                        ("GASKET-ABC", 4, 72),  # Seals/moderate-high demand
                        ("O-RING-XYZ", 6, 108),
                        ("SEAL-555", 7, 126),
                        ("IN-718-PLATE", 8, 96),  # Alloys/moderate demand
                        ("TI-6AL-4V-BAR", 9, 108),
                        ("HA-230-ROD", 10, 120),
                        ("SENSOR-TEMP", 11, 88),  # Electronics/lower demand
                        ("CONTROL-UNIT", 12, 96),
                        ("CERAMIC-COAT", 13, 130),  # Coatings/lower demand
                        ("THERMAL-SHIELD", 14, 140),
                        ("CORROSION-PROTECT", 15, 150),
                        ("GENERIC-PART", 16, 192),  # Default
                    ],
                )
                def test_estimate_annual_demand(item_id, reorder_point, expected):
                    agent = InventoryAgent(name="TestAgent", kernel=None)
                    result = agent._estimate_annual_demand(item_id, reorder_point)
                    assert result == expected
