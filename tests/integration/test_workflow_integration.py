"""
Integration tests for workflow components
"""

import asyncio
from datetime import datetime

import pytest
from mock import AsyncMock, MagicMock

from src.agents.bom_generator_agent import BOMGeneratorAgent
from src.agents.inventory_agent import InventoryAgent
from src.services.semantic_kernel_service import SemanticKernelService
from src.workflows.supply_chain_orchestrator import SupplyChainOrchestrator
from tests.fixtures.test_data import WORKFLOW_TEST_CASES, azure_config


@pytest.mark.integration
class TestWorkflowIntegration:
    """Integration tests for workflow components"""

    @pytest.fixture
    def sk_service(self):
        """Create actual SemanticKernelService for integration tests."""
        # Use test Azure configuration
        config = {**azure_config, "use_mocks": True}  # Flag to use mocks in integration
        return SemanticKernelService(config)

    @pytest.fixture
    def integrated_orchestrator(self, sk_service):
        """Create orchestrator with integrated agents."""
        # Create real agents with shared kernel
        kernel = sk_service.create_kernel("integration_test")

        bom_agent = BOMGeneratorAgent(name="BOM_Integration", kernel=kernel)

        inventory_agent = InventoryAgent(name="Inventory_Integration", kernel=kernel)

        # Create orchestrator
        orchestrator = SupplyChainOrchestrator()
        orchestrator.bom_agent = bom_agent
        orchestrator.inventory_agent = inventory_agent

        return orchestrator

    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_bom_to_inventory_integration(self, integrated_orchestrator):
        """Test integration between BOM generation and inventory check."""
        product_spec = {
            "product_name": "Integration Test Turbine",
            "model": "INT-TEST-001",
            "quantity": 5,
            "priority": "medium",
        }

        # Generate BOM
        bom_result = await integrated_orchestrator.bom_agent.generate_bom(product_spec)
        assert bom_result["status"] == "success"
        assert "components" in bom_result

        # Check inventory with generated BOM
        components = bom_result["components"]
        inventory_result = (
            await integrated_orchestrator.inventory_agent.check_inventory(components)
        )

        # Verify integration
        assert inventory_result["status"] == "success"
        assert "inventory_status" in inventory_result
        assert len(inventory_result["inventory_status"]) > 0

    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_complete_workflow_integration(self):
        """Test complete workflow integration with all agents."""
        # This test requires actual Azure services or comprehensive mocks
        # For now, we'll test the orchestration logic

        orchestrator = SupplyChainOrchestrator()

        # Mock agents with realistic responses
        orchestrator.bom_agent = MagicMock()
        orchestrator.inventory_agent = MagicMock()
        orchestrator.supplier_agent = MagicMock()
        orchestrator.po_agent = MagicMock()

        # Setup mock responses
        orchestrator.bom_agent.generate_bom.return_value = {
            "components": [
                {"component_id": "COMP-001", "quantity": 10},
                {"component_id": "COMP-002", "quantity": 50},
            ],
            "status": "success",
        }

        orchestrator.inventory_agent.check_inventory.return_value = {
            "inventory_status": {
                "COMP-001": {"available": 5, "reserved": 0},
                "COMP-002": {"available": 100, "reserved": 0},
            },
            "shortages": [{"component_id": "COMP-001", "deficit": 5}],
            "status": "success",
        }

        orchestrator.supplier_agent.analyze_suppliers.return_value = {
            "recommended_suppliers": [
                {
                    "supplier_id": "SUP-001",
                    "name": "Test Supplier",
                    "score": 95,
                    "items": ["COMP-001"],
                }
            ],
            "status": "success",
        }

        orchestrator.po_agent.create_purchase_order.return_value = {
            "purchase_order": {
                "po_id": "PO-INT-001",
                "supplier_id": "SUP-001",
                "items": [{"component_id": "COMP-001", "quantity": 5}],
                "status": "created",
            },
            "status": "success",
        }

        # Execute workflow
        result = await orchestrator.orchestrate_workflow(
            WORKFLOW_TEST_CASES[0]["product_spec"]
        )

        # Verify workflow execution
        assert result["status"] == "completed"
        assert len(result["steps"]) == 4  # BOM, Inventory, Suppliers, PO

        # Verify data flow between steps
        assert (
            result["steps"]["bom_generation"]["output"]["components"]
            == orchestrator.bom_agent.generate_bom.return_value["components"]
        )

    @pytest.mark.asyncio
    async def test_concurrent_workflow_execution(self):
        """Test concurrent execution of multiple workflows."""
        orchestrator = SupplyChainOrchestrator()

        # Create mock agents
        orchestrator.bom_agent = MagicMock()
        orchestrator.inventory_agent = MagicMock()

        # Configure mock responses with slight delays
        async def mock_bom_generation(spec):
            await asyncio.sleep(0.05)
            return {"components": [], "status": "success"}

        async def mock_inventory_check(components):
            await asyncio.sleep(0.05)
            return {"inventory_status": {}, "status": "success"}

        orchestrator.bom_agent.generate_bom = mock_bom_generation
        orchestrator.inventory_agent.check_inventory = mock_inventory_check

        # Execute multiple workflows concurrently
        workflows = [
            orchestrator.orchestrate_workflow({"name": f"Product {i}"})
            for i in range(5)
        ]

        start_time = datetime.now()
        results = await asyncio.gather(*workflows)
        end_time = datetime.now()

        execution_time = (end_time - start_time).total_seconds()

        # Verify all workflows completed
        assert len(results) == 5
        for result in results:
            assert result["status"] == "completed"

        # Concurrent execution should be faster than sequential
        # (5 workflows * 0.1s each = 0.5s sequential, concurrent should be ~0.1s)
        assert execution_time < 0.3

    @pytest.mark.asyncio
    async def test_error_propagation_in_workflow(self):
        """Test error propagation through workflow steps."""
        orchestrator = SupplyChainOrchestrator()

        # Setup BOM agent to fail
        orchestrator.bom_agent = MagicMock()
        orchestrator.bom_agent.generate_bom.return_value = {
            "status": "error",
            "error": "BOM generation failed: Invalid product specification",
        }

        # Other agents should not be called if BOM fails
        orchestrator.inventory_agent = MagicMock()
        orchestrator.supplier_agent = MagicMock()
        orchestrator.po_agent = MagicMock()

        result = await orchestrator.orchestrate_workflow({"name": "Invalid Product"})

        assert result["status"] == "failed"
        assert "BOM generation failed" in result["error"]

        # Verify subsequent agents were not called
        orchestrator.inventory_agent.check_inventory.assert_not_called()
        orchestrator.supplier_agent.analyze_suppliers.assert_not_called()
        orchestrator.po_agent.create_purchase_order.assert_not_called()

    @pytest.mark.asyncio
    async def test_data_consistency_across_workflow(self):
        """Test data consistency as it flows through workflow."""
        orchestrator = SupplyChainOrchestrator()

        # Track data through workflow
        test_data = {
            "product_id": "TEST-001",
            "components": [
                {"component_id": "COMP-001", "quantity": 10},
                {"component_id": "COMP-002", "quantity": 20},
            ],
        }

        # Setup agents to pass data through
        orchestrator.bom_agent = MagicMock()
        orchestrator.bom_agent.generate_bom.return_value = {
            "components": test_data["components"],
            "product_id": test_data["product_id"],
            "status": "success",
        }

        orchestrator.inventory_agent = MagicMock()
        orchestrator.inventory_agent.check_inventory = AsyncMock(
            side_effect=lambda components: {
                "inventory_status": {
                    c["component_id"]: {"available": 100} for c in components
                },
                "status": "success",
            }
        )

        orchestrator.supplier_agent = MagicMock()
        orchestrator.supplier_agent.analyze_suppliers = AsyncMock(
            side_effect=lambda shortages: {
                "recommended_suppliers": [{"supplier_id": "SUP-001"}],
                "status": "success",
            }
        )

        result = await orchestrator.orchestrate_workflow(
            {"product_id": test_data["product_id"]}
        )

        # Verify data consistency
        assert (
            result["steps"]["bom_generation"]["output"]["product_id"]
            == test_data["product_id"]
        )

        # Component IDs should be consistent through workflow
        bom_components = result["steps"]["bom_generation"]["output"]["components"]
        inventory_check = result["steps"]["inventory_check"]["output"]

        for component in bom_components:
            component_id = component["component_id"]
            assert component_id in inventory_check["inventory_status"]
