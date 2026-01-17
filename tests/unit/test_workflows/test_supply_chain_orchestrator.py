"""
Unit tests for Supply Chain Orchestrator
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
import asyncio

from src.workflows.supply_chain_orchestrator import SupplyChainOrchestrator
from tests.fixtures.test_data import WORKFLOW_TEST_CASES


class TestSupplyChainOrchestrator:
    """Test suite for SupplyChainOrchestrator"""

    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator with mocked agents."""
        orchestrator = SupplyChainOrchestrator()

        # Mock all agents
        orchestrator.bom_agent = MagicMock()
        orchestrator.bom_agent.generate_bom = MagicMock()

        orchestrator.inventory_agent = MagicMock()
        orchestrator.inventory_agent.check_inventory = MagicMock()

        orchestrator.supplier_agent = MagicMock()
        orchestrator.supplier_agent.analyze_suppliers = MagicMock()

        orchestrator.po_agent = MagicMock()
        orchestrator.po_agent.create_purchase_order = MagicMock()

        orchestrator.validator_agent = MagicMock()
        orchestrator.validator_agent.validate_workflow = MagicMock()

        return orchestrator

    @pytest.mark.asyncio
    async def test_orchestrate_complete_workflow(self, orchestrator):
        """Test complete supply chain workflow."""
        product_spec = WORKFLOW_TEST_CASES[0]["product_spec"]

        # Mock agent responses
        orchestrator.bom_agent.generate_bom.return_value = {
            "components": [],
            "status": "success",
        }
        orchestrator.inventory_agent.check_inventory.return_value = {
            "inventory_status": {},
            "status": "success",
        }
        orchestrator.supplier_agent.analyze_suppliers.return_value = {
            "recommended_suppliers": [],
            "status": "success",
        }
        orchestrator.po_agent.create_purchase_order.return_value = {
            "purchase_order": {},
            "status": "success",
        }
        orchestrator.validator_agent.validate_workflow.return_value = {
            "is_valid": True,
            "validation_details": {},
        }

        result = await orchestrator.orchestrate_workflow(product_spec)

        # Verify all agents were called
        orchestrator.bom_agent.generate_bom.assert_called_once()
        orchestrator.inventory_agent.check_inventory.assert_called_once()
        orchestrator.supplier_agent.analyze_suppliers.assert_called_once()
        orchestrator.po_agent.create_purchase_order.assert_called_once()
        orchestrator.validator_agent.validate_workflow.assert_called_once()

        # Verify result structure
        assert "workflow_id" in result
        assert "steps" in result
        assert "status" in result
        assert result["status"] == "completed"

    @pytest.mark.asyncio
    async def test_orchestrate_with_failure(self, orchestrator):
        """Test workflow with agent failure."""
        product_spec = {"name": "Test Product"}

        # Mock agent failure
        orchestrator.bom_agent.generate_bom.return_value = {
            "status": "error",
            "error": "Generation failed",
        }

        result = await orchestrator.orchestrate_workflow(product_spec)

        assert result["status"] == "failed"
        assert "error" in result
        # Should not call subsequent agents
        orchestrator.inventory_agent.check_inventory.assert_not_called()

    @pytest.mark.asyncio
    async def test_parallel_workflow_execution(self, orchestrator):
        """Test parallel execution of workflow steps."""

        # Configure agents for parallel execution
        async def _delayed_success(_):
            await asyncio.sleep(0.1)
            return {"status": "success"}

        orchestrator.inventory_agent.check_inventory = AsyncMock(
            side_effect=_delayed_success
        )
        orchestrator.supplier_agent.analyze_suppliers = AsyncMock(
            side_effect=_delayed_success
        )

        import time

        start_time = time.time()
        await orchestrator.orchestrate_workflow(WORKFLOW_TEST_CASES[0]["product_spec"])
        end_time = time.time()

        # Parallel execution should be faster than sequential
        execution_time = end_time - start_time
        assert execution_time < 0.5  # Should be less than sequential time

    @pytest.mark.asyncio
    async def test_workflow_routing_logic(self, orchestrator):
        """Test workflow routing based on product type."""
        test_cases = [
            {
                "input": {"product_type": "turbine_blade", "priority": "high"},
                "expected_route": "full_workflow",
            },
            {
                "input": {"product_type": "standard_component", "priority": "low"},
                "expected_route": "quick_check",
            },
        ]

        for test_case in test_cases:
            route = orchestrator._determine_workflow_route(test_case["input"])
            assert route == test_case["expected_route"]

    @pytest.mark.asyncio
    async def test_workflow_validation(self, orchestrator):
        """Test workflow validation step."""
        workflow_data = {
            "bom": {},
            "inventory": {},
            "suppliers": {},
            "purchase_order": {},
        }

        orchestrator.validator_agent.validate_workflow.return_value = {
            "is_valid": True,
            "validation_details": {
                "compliance_check": "passed",
                "cost_optimization": "achieved",
            },
        }

        validation_result = await orchestrator._validate_workflow(workflow_data)

        assert validation_result["is_valid"]
        assert "validation_details" in validation_result

    @pytest.mark.asyncio
    async def test_error_handling_and_retry(self, orchestrator):
        """Test error handling and retry logic."""
        product_spec = {"name": "Test Product"}

        # Mock agent that fails first time, succeeds on retry
        call_count = 0

        async def mock_bom_generation(x):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return {"status": "error", "error": "Temporary failure"}
            return {"components": [], "status": "success"}

        orchestrator.bom_agent.generate_bom = AsyncMock(side_effect=mock_bom_generation)

        result = await orchestrator.orchestrate_workflow(product_spec, max_retries=2)

        assert call_count == 2  # Should retry once
        assert result["status"] == "completed"

        @pytest.mark.asyncio
        async def test_orchestrate_workflow_success(monkeypatch):
            orchestrator = SupplyChainOrchestrator()

            # Mock orchestrate_supply_chain to simulate a successful workflow
            class ResultObj:
                success = True
                data = {
                    "bom": {"components": ["A", "B"], "status": "success"},
                    "inventory": {
                        "inventory_status": {"A": "ok", "B": "ok"},
                        "status": "success",
                    },
                    "suppliers": [{"supplier_id": "S1", "score": 0.9}],
                    "purchase_orders": {
                        "purchase_order": {
                            "items": [{"component_id": "A", "quantity": 1}]
                        }
                    },
                }
                workflow_steps = [
                    "bom_generation",
                    "inventory_check",
                    "supplier_analysis",
                    "purchase_order_creation",
                ]
                errors = []

            monkeypatch.setattr(
                orchestrator,
                "orchestrate_supply_chain",
                AsyncMock(return_value=ResultObj()),
            )
            orchestrator.validator_agent = MagicMock()
            orchestrator.validator_agent.validate_workflow = AsyncMock(
                return_value={"is_valid": True}
            )

            product_spec = {"product_name": "Test", "quantity": 10}
            result = await orchestrator.orchestrate_workflow(product_spec)

            assert result["status"] == "completed"
            assert "workflow_id" in result
            assert "steps" in result
            assert "bom_generation" in result["steps"]
            assert "inventory_check" in result["steps"]
            assert "supplier_analysis" in result["steps"]
            assert "purchase_order_creation" in result["steps"]
            assert "validation" in result["steps"]
            assert result["steps"]["bom_generation"]["status"] == "success"
            assert result["steps"]["inventory_check"]["status"] == "success"
            assert result["steps"]["supplier_analysis"]["status"] == "success"
            assert result["steps"]["purchase_order_creation"]["status"] == "success"
            assert result["steps"]["validation"]["status"] == "success"
            assert result["execution_mode"] == "sequential"

        @pytest.mark.asyncio
        async def test_orchestrate_workflow_failed_validation(monkeypatch):
            orchestrator = SupplyChainOrchestrator()

            # Mock orchestrate_supply_chain to simulate a failed workflow
            class ResultObj:
                success = False
                data = {
                    "bom": {"components": [], "status": "error"},
                    "inventory": None,
                    "suppliers": None,
                    "purchase_orders": None,
                }
                workflow_steps = ["bom_generation"]
                errors = ["bom_generation_failed"]

            monkeypatch.setattr(
                orchestrator,
                "orchestrate_supply_chain",
                AsyncMock(return_value=ResultObj()),
            )
            orchestrator.validator_agent = MagicMock()
            orchestrator.validator_agent.validate_workflow = AsyncMock(
                return_value={"is_valid": False}
            )

            product_spec = {"product_name": "Test", "quantity": 10}
            result = await orchestrator.orchestrate_workflow(product_spec)

            assert result["status"] == "failed"
            assert "error" in result
            assert result["error"] == "bom_generation_failed"
            assert result["steps"]["bom_generation"]["status"] == "failed"
            assert "validation" in result["steps"]
            assert result["steps"]["validation"]["status"] == "failed"

        @pytest.mark.asyncio
        async def test_orchestrate_workflow_input_validation(monkeypatch):
            orchestrator = SupplyChainOrchestrator()
            # Should fail fast if product_name is empty or quantity <= 0
            result = await orchestrator.orchestrate_workflow(
                {"product_name": "", "quantity": 10}
            )
            assert result["status"] == "failed"
            assert result["error"] == "validation_failed"

            result = await orchestrator.orchestrate_workflow(
                {"product_name": "X", "quantity": 0}
            )
            assert result["status"] == "failed"
            assert result["error"] == "validation_failed"

        @pytest.mark.asyncio
        async def test_orchestrate_workflow_supplier_filters(monkeypatch):
            orchestrator = SupplyChainOrchestrator()

            # Mock orchestrate_supply_chain to return suppliers with scores
            class ResultObj:
                success = True
                data = {
                    "bom": {"components": ["A"], "status": "success"},
                    "inventory": {"inventory_status": {"A": "ok"}, "status": "success"},
                    "suppliers": [
                        {"supplier_id": "S1", "score": 0.5},
                        {"supplier_id": "S2", "score": 0.9},
                    ],
                    "purchase_orders": {
                        "purchase_order": {
                            "items": [{"component_id": "A", "quantity": 1}]
                        }
                    },
                }
                workflow_steps = [
                    "bom_generation",
                    "inventory_check",
                    "supplier_analysis",
                    "purchase_order_creation",
                ]
                errors = []

            monkeypatch.setattr(
                orchestrator,
                "orchestrate_supply_chain",
                AsyncMock(return_value=ResultObj()),
            )
            orchestrator.validator_agent = MagicMock()
            orchestrator.validator_agent.validate_workflow = AsyncMock(
                return_value={"is_valid": True}
            )

            product_spec = {"product_name": "Test", "quantity": 10}
            custom_config = {
                "supplier_filters": {
                    "must_be_domestic": True,
                    "required_certifications": ["ISO9001"],
                    "minimum_quality_score": 80,
                }
            }
            result = await orchestrator.orchestrate_workflow(
                product_spec, custom_config=custom_config
            )

            suppliers = result["steps"]["supplier_analysis"]["output"][
                "recommended_suppliers"
            ]
            assert all(s.get("domestic") for s in suppliers)
            assert all("ISO9001" in s.get("certifications", []) for s in suppliers)
            assert all(s.get("quality_score", 0) >= 80 for s in suppliers)

        @pytest.mark.asyncio
        async def test_orchestrate_workflow_parallel_execution(monkeypatch):
            orchestrator = SupplyChainOrchestrator()

            # Simulate batch_size or quantity >= 50 triggers parallel mode
            class ResultObj:
                success = True
                data = {
                    "bom": {"components": ["A"], "status": "success"},
                    "inventory": {"inventory_status": {"A": "ok"}, "status": "success"},
                    "suppliers": [],
                    "purchase_orders": {
                        "purchase_order": {
                            "items": [{"component_id": "A", "quantity": 1}]
                        }
                    },
                }
                workflow_steps = [
                    "bom_generation",
                    "inventory_check",
                    "supplier_analysis",
                    "purchase_order_creation",
                ]
                errors = []

            monkeypatch.setattr(
                orchestrator,
                "orchestrate_supply_chain",
                AsyncMock(return_value=ResultObj()),
            )
            orchestrator.validator_agent = MagicMock()
            orchestrator.validator_agent.validate_workflow = AsyncMock(
                return_value={"is_valid": True}
            )

            # Test with batch_size
            product_spec = {"product_name": "Test", "quantity": 10, "batch_size": 100}
            result = await orchestrator.orchestrate_workflow(product_spec)
            assert result["execution_mode"] == "parallel"

            # Test with quantity >= 50
            product_spec = {"product_name": "Test", "quantity": 50}
            result = await orchestrator.orchestrate_workflow(product_spec)
            assert result["execution_mode"] == "parallel"

            # Test with quantity < 50 and no batch_size
            product_spec = {"product_name": "Test", "quantity": 10}
            result = await orchestrator.orchestrate_workflow(product_spec)
            assert result["execution_mode"] == "sequential"

            @pytest.mark.asyncio
            async def test_orchestrate_workflow_success(monkeypatch):
                orchestrator = SupplyChainOrchestrator()

                # Mock orchestrate_supply_chain to simulate a successful workflow
                class ResultObj:
                    success = True
                    data = {
                        "bom": {"components": ["A", "B"], "status": "success"},
                        "inventory": {
                            "inventory_status": {"A": "ok", "B": "ok"},
                            "status": "success",
                        },
                        "suppliers": [{"supplier_id": "S1", "score": 0.9}],
                        "purchase_orders": {
                            "purchase_order": {
                                "items": [{"component_id": "A", "quantity": 1}]
                            }
                        },
                    }
                    workflow_steps = [
                        "bom_generation",
                        "inventory_check",
                        "supplier_analysis",
                        "purchase_order_creation",
                    ]
                    errors = []

                monkeypatch.setattr(
                    orchestrator,
                    "orchestrate_supply_chain",
                    AsyncMock(return_value=ResultObj()),
                )
                orchestrator.validator_agent = MagicMock()
                orchestrator.validator_agent.validate_workflow = AsyncMock(
                    return_value={"is_valid": True}
                )

                product_spec = {"product_name": "Test", "quantity": 10}
                result = await orchestrator.orchestrate_workflow(product_spec)

                assert result["status"] == "completed"
                assert "workflow_id" in result
                assert "steps" in result
                assert "bom_generation" in result["steps"]
                assert "inventory_check" in result["steps"]
                assert "supplier_analysis" in result["steps"]
                assert "purchase_order_creation" in result["steps"]
                assert "validation" in result["steps"]
                assert result["steps"]["bom_generation"]["status"] == "success"
                assert result["steps"]["inventory_check"]["status"] == "success"
                assert result["steps"]["supplier_analysis"]["status"] == "success"
                assert result["steps"]["purchase_order_creation"]["status"] == "success"
                assert result["steps"]["validation"]["status"] == "success"
                assert result["execution_mode"] == "sequential"

            @pytest.mark.asyncio
            async def test_orchestrate_workflow_failed_validation(monkeypatch):
                orchestrator = SupplyChainOrchestrator()

                # Mock orchestrate_supply_chain to simulate a failed workflow
                class ResultObj:
                    success = False
                    data = {
                        "bom": {"components": [], "status": "error"},
                        "inventory": None,
                        "suppliers": None,
                        "purchase_orders": None,
                    }
                    workflow_steps = ["bom_generation"]
                    errors = ["bom_generation_failed"]

                monkeypatch.setattr(
                    orchestrator,
                    "orchestrate_supply_chain",
                    AsyncMock(return_value=ResultObj()),
                )
                orchestrator.validator_agent = MagicMock()
                orchestrator.validator_agent.validate_workflow = AsyncMock(
                    return_value={"is_valid": False}
                )

                product_spec = {"product_name": "Test", "quantity": 10}
                result = await orchestrator.orchestrate_workflow(product_spec)

                assert result["status"] == "failed"
                assert "error" in result
                assert result["error"] == "bom_generation_failed"
                assert result["steps"]["bom_generation"]["status"] == "failed"
                assert "validation" in result["steps"]
                assert result["steps"]["validation"]["status"] == "failed"

            @pytest.mark.asyncio
            async def test_orchestrate_workflow_input_validation(monkeypatch):
                orchestrator = SupplyChainOrchestrator()
                # Should fail fast if product_name is empty or quantity <= 0
                result = await orchestrator.orchestrate_workflow(
                    {"product_name": "", "quantity": 10}
                )
                assert result["status"] == "failed"
                assert result["error"] == "validation_failed"

                result = await orchestrator.orchestrate_workflow(
                    {"product_name": "X", "quantity": 0}
                )
                assert result["status"] == "failed"
                assert result["error"] == "validation_failed"

            @pytest.mark.asyncio
            async def test_orchestrate_workflow_supplier_filters(monkeypatch):
                orchestrator = SupplyChainOrchestrator()

                # Mock orchestrate_supply_chain to return suppliers with scores
                class ResultObj:
                    success = True
                    data = {
                        "bom": {"components": ["A"], "status": "success"},
                        "inventory": {
                            "inventory_status": {"A": "ok"},
                            "status": "success",
                        },
                        "suppliers": [
                            {"supplier_id": "S1", "score": 0.5},
                            {"supplier_id": "S2", "score": 0.9},
                        ],
                        "purchase_orders": {
                            "purchase_order": {
                                "items": [{"component_id": "A", "quantity": 1}]
                            }
                        },
                    }
                    workflow_steps = [
                        "bom_generation",
                        "inventory_check",
                        "supplier_analysis",
                        "purchase_order_creation",
                    ]
                    errors = []

                monkeypatch.setattr(
                    orchestrator,
                    "orchestrate_supply_chain",
                    AsyncMock(return_value=ResultObj()),
                )
                orchestrator.validator_agent = MagicMock()
                orchestrator.validator_agent.validate_workflow = AsyncMock(
                    return_value={"is_valid": True}
                )

                product_spec = {"product_name": "Test", "quantity": 10}
                custom_config = {
                    "supplier_filters": {
                        "must_be_domestic": True,
                        "required_certifications": ["ISO9001"],
                        "minimum_quality_score": 80,
                    }
                }
                result = await orchestrator.orchestrate_workflow(
                    product_spec, custom_config=custom_config
                )

                suppliers = result["steps"]["supplier_analysis"]["output"][
                    "recommended_suppliers"
                ]
                assert all(s.get("domestic") for s in suppliers)
                assert all("ISO9001" in s.get("certifications", []) for s in suppliers)
                assert all(s.get("quality_score", 0) >= 80 for s in suppliers)

            @pytest.mark.asyncio
            async def test_orchestrate_workflow_parallel_execution(monkeypatch):
                orchestrator = SupplyChainOrchestrator()

                # Simulate batch_size or quantity >= 50 triggers parallel mode
                class ResultObj:
                    success = True
                    data = {
                        "bom": {"components": ["A"], "status": "success"},
                        "inventory": {
                            "inventory_status": {"A": "ok"},
                            "status": "success",
                        },
                        "suppliers": [],
                        "purchase_orders": {
                            "purchase_order": {
                                "items": [{"component_id": "A", "quantity": 1}]
                            }
                        },
                    }
                    workflow_steps = [
                        "bom_generation",
                        "inventory_check",
                        "supplier_analysis",
                        "purchase_order_creation",
                    ]
                    errors = []

                monkeypatch.setattr(
                    orchestrator,
                    "orchestrate_supply_chain",
                    AsyncMock(return_value=ResultObj()),
                )
                orchestrator.validator_agent = MagicMock()
                orchestrator.validator_agent.validate_workflow = AsyncMock(
                    return_value={"is_valid": True}
                )

                # Test with batch_size
                product_spec = {
                    "product_name": "Test",
                    "quantity": 10,
                    "batch_size": 100,
                }
                result = await orchestrator.orchestrate_workflow(product_spec)
                assert result["execution_mode"] == "parallel"

                # Test with quantity >= 50
                product_spec = {"product_name": "Test", "quantity": 50}
                result = await orchestrator.orchestrate_workflow(product_spec)
                assert result["execution_mode"] == "parallel"

                # Test with quantity < 50 and no batch_size
                product_spec = {"product_name": "Test", "quantity": 10}
                result = await orchestrator.orchestrate_workflow(product_spec)
                assert result["execution_mode"] == "sequential"
