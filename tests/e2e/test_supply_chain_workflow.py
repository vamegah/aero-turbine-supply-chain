"""
End-to-end tests for complete supply chain workflow
"""

import asyncio
import json
from datetime import datetime

import pytest

from src.services.azure_services import AzureServices
from src.services.semantic_kernel_service import SemanticKernelService
from src.workflows.supply_chain_orchestrator import SupplyChainOrchestrator
from tests.fixtures.test_data import azure_config


@pytest.mark.e2e
@pytest.mark.slow
class TestSupplyChainWorkflowE2E:
    """End-to-end tests for complete supply chain workflow"""

    @pytest.fixture(scope="class")
    def e2e_config(self):
        """E2E test configuration."""
        return {
            "use_real_services": False,  # Set to True for actual Azure tests
            "test_timeout": 30,  # seconds
            "max_retries": 3,
        }

    @pytest.fixture(scope="class")
    async def e2e_orchestrator(self, e2e_config):
        """Create orchestrator for E2E tests."""
        # Create services
        sk_service = SemanticKernelService(azure_config)
        azure_service = AzureServices(azure_config)

        # Create orchestrator with all real agents
        orchestrator = SupplyChainOrchestrator()

        # Initialize with real services if configured
        if e2e_config["use_real_services"]:
            await orchestrator.initialize(
                sk_service=sk_service, azure_service=azure_service
            )
        else:
            # Use comprehensive mocks for E2E testing
            await orchestrator.initialize_with_mocks()

        return orchestrator

    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_complete_turbine_blade_workflow(self, e2e_orchestrator):
        """
        Complete E2E test for turbine blade manufacturing workflow.

        This test simulates a real-world scenario from product specification
        to purchase order generation.
        """
        print("\n" + "=" * 60)
        print("Starting E2E Test: Turbine Blade Manufacturing Workflow")
        print("=" * 60)

        # Product specification
        product_spec = {
            "product_id": "E2E-TB-001",
            "product_name": "High-Pressure Turbine Blade",
            "model": "TB-A350-XWB",
            "quantity": 25,
            "material_specifications": {
                "blade_material": "Inconel 718",
                "coating": "Thermal Barrier Coating",
                "tolerance": "±0.005mm",
            },
            "delivery_deadline": datetime.now().isoformat(),
            "priority": "high",
            "budget_constraint": 500000.00,
        }

        # Execute complete workflow
        start_time = datetime.now()

        try:
            result = await e2e_orchestrator.orchestrate_workflow(
                product_spec=product_spec, workflow_type="full_manufacturing"
            )

            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()

            print(f"\nWorkflow Execution Time: {execution_time:.2f} seconds")
            print(f"Workflow Status: {result['status']}")

            # Assertions for successful workflow
            assert (
                result["status"] == "completed"
            ), f"Workflow failed: {result.get('error', 'Unknown error')}"
            assert "workflow_id" in result
            assert "steps" in result

            # Verify all steps were executed
            expected_steps = [
                "bom_generation",
                "inventory_check",
                "supplier_analysis",
                "purchase_order_creation",
                "validation",
            ]

            for step in expected_steps:
                assert step in result["steps"], f"Missing step: {step}"
                assert result["steps"][step]["status"] == "success"

            # Verify BOM was generated
            bom_step = result["steps"]["bom_generation"]
            assert "components" in bom_step["output"]
            assert len(bom_step["output"]["components"]) > 0

            # Verify inventory was checked
            inventory_step = result["steps"]["inventory_check"]
            assert "inventory_status" in inventory_step["output"]

            # Verify suppliers were analyzed
            supplier_step = result["steps"]["supplier_analysis"]
            assert "recommended_suppliers" in supplier_step["output"]

            # Verify purchase order was created
            po_step = result["steps"]["purchase_order_creation"]
            assert "purchase_order" in po_step["output"]

            # Verify final validation
            validation_step = result["steps"]["validation"]
            assert validation_step["output"]["is_valid"]

            print("\n✓ All workflow steps completed successfully")
            bom_count = len(bom_step["output"]["components"])
            print(f"✓ Generated {bom_count} BOM components")
            analyzed_count = len(supplier_step["output"]["recommended_suppliers"])
            print(f"✓ Analyzed {analyzed_count} suppliers")
            po_id = po_step["output"]["purchase_order"].get("po_id", "Generated")
            print(f"✓ Created PO: {po_id}")

            # Save test results for analysis
            self._save_test_results(result, "turbine_blade_workflow")

            return result

        except Exception as e:
            print(f"\n✗ Workflow failed with error: {str(e)}")
            raise

    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_high_volume_workflow(self, e2e_orchestrator):
        """
        E2E test for high-volume manufacturing scenario.
        """
        print("\n" + "=" * 60)
        print("Starting E2E Test: High-Volume Manufacturing Workflow")
        print("=" * 60)

        product_spec = {
            "product_name": "Compressor Disk",
            "model": "CD-787-MAX",
            "quantity": 100,  # High volume
            "priority": "urgent",
            "batch_size": 10,
        }

        start_time = datetime.now()
        result = await e2e_orchestrator.orchestrate_workflow(
            product_spec=product_spec, workflow_type="high_volume"
        )
        end_time = datetime.now()

        execution_time = (end_time - start_time).total_seconds()
        print(f"\nHigh-volume workflow executed in {execution_time:.2f} seconds")

        # Verify parallel processing was used
        assert result["execution_mode"] == "parallel"
        assert execution_time < 15  # Should be faster than sequential

        self._save_test_results(result, "high_volume_workflow")

    @pytest.mark.asyncio
    @pytest.mark.timeout(20)
    async def test_workflow_with_insufficient_inventory(self, e2e_orchestrator):
        """
        E2E test for scenario with inventory shortages.
        """
        print("\n" + "=" * 60)
        print("Starting E2E Test: Workflow with Inventory Shortages")
        print("=" * 60)

        product_spec = {
            "product_name": "Advanced Turbine Nozzle",
            "model": "TN-777X",
            "quantity": 50,
            "components": [
                {"name": "Rare Earth Magnet", "quantity": 100},
                {"name": "Carbon Composite Sheet", "quantity": 200},
            ],
        }

        result = await e2e_orchestrator.orchestrate_workflow(product_spec)

        # Should still complete, but with purchase orders for shortages
        assert result["status"] == "completed"

        inventory_step = result["steps"]["inventory_check"]
        assert len(inventory_step["output"]["shortages"]) > 0

        po_step = result["steps"]["purchase_order_creation"]
        po_items = po_step["output"]["purchase_order"]["items"]

        # Verify PO includes shortage items
        assert len(po_items) == len(inventory_step["output"]["shortages"])

        handled_shortages = len(inventory_step["output"]["shortages"])
        print(f"\n✓ Handled {handled_shortages} inventory shortages")
        self._save_test_results(result, "shortage_workflow")

    @pytest.mark.asyncio
    @pytest.mark.timeout(25)
    async def test_workflow_error_recovery(self, e2e_orchestrator):
        """
        E2E test for workflow error recovery.
        """
        print("\n" + "=" * 60)
        print("Starting E2E Test: Workflow Error Recovery")
        print("=" * 60)

        # Test with invalid product spec to trigger errors
        product_spec = {
            "product_name": "",  # Invalid: empty name
            "quantity": -10,  # Invalid: negative quantity
        }

        result = await e2e_orchestrator.orchestrate_workflow(
            product_spec, max_retries=2
        )

        # Should fail with validation errors
        assert result["status"] == "failed"
        assert "error" in result
        assert "retry_count" in result

        print(f"\n✓ Error recovery handled {result.get('retry_count', 0)} retries")
        self._save_test_results(result, "error_recovery_workflow")

    @pytest.mark.asyncio
    @pytest.mark.timeout(45)
    async def test_concurrent_multiple_workflows(self, e2e_orchestrator):
        """
        E2E test for concurrent execution of multiple workflows.
        """
        print("\n" + "=" * 60)
        print("Starting E2E Test: Concurrent Multiple Workflows")
        print("=" * 60)

        # Define multiple concurrent workflows
        workflow_specs = [
            {
                "product_name": f"Test Product {i}",
                "model": f"MOD-{i:03d}",
                "quantity": 10 + i,
                "priority": "medium",
            }
            for i in range(5)  # 5 concurrent workflows
        ]

        start_time = datetime.now()

        # Execute all workflows concurrently
        tasks = [e2e_orchestrator.orchestrate_workflow(spec) for spec in workflow_specs]

        results = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = datetime.now()

        total_time = (end_time - start_time).total_seconds()
        sequential_estimate = 5 * 5  # 5 workflows * 5 seconds each (estimated)

        print(f"\nConcurrent execution time: {total_time:.2f} seconds")
        print(f"Estimated sequential time: {sequential_estimate:.2f} seconds")
        print(f"Concurrency speedup: {sequential_estimate/total_time:.2f}x")

        # Verify results
        successful = 0
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                print(f"Workflow {i} failed: {result}")
            elif result["status"] == "completed":
                successful += 1

        print(
            f"\n✓ {successful}/{len(workflow_specs)} workflows completed successfully"
        )

        # Save performance metrics
        self._save_performance_metrics(
            {
                "concurrent_workflows": len(workflow_specs),
                "execution_time_seconds": total_time,
                "success_rate": successful / len(workflow_specs),
                "avg_time_per_workflow": total_time / len(workflow_specs),
            }
        )

    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_workflow_with_custom_rules(self, e2e_orchestrator):
        """
        E2E test for workflow with custom business rules.
        """
        print("\n" + "=" * 60)
        print("Starting E2E Test: Workflow with Custom Business Rules")
        print("=" * 60)

        product_spec = {
            "product_name": "Military Grade Turbine",
            "model": "MIL-TB-001",
            "quantity": 15,
            "priority": "critical",
            "special_requirements": {
                "domestic_sourcing": True,  # Must use domestic suppliers
                "export_controlled": True,  # ITAR restrictions apply
                "quality_level": "AS9100D",
                "traceability": "full",
            },
        }

        # Apply custom business rules
        custom_config = {
            "supplier_filters": {
                "must_be_domestic": True,
                "minimum_quality_score": 95,
                "required_certifications": ["AS9100", "ITAR"],
            },
            "validation_rules": {"strict_traceability": True, "dual_inspection": True},
        }

        result = await e2e_orchestrator.orchestrate_workflow(
            product_spec=product_spec, custom_config=custom_config
        )

        assert result["status"] == "completed"

        # Verify custom rules were applied
        supplier_step = result["steps"]["supplier_analysis"]
        suppliers = supplier_step["output"]["recommended_suppliers"]

        for supplier in suppliers:
            assert supplier["domestic"]
            assert supplier["quality_score"] >= 95
            assert "ITAR" in supplier["certifications"]

        applied_filters = len(custom_config["supplier_filters"])
        print(f"\n✓ Applied {applied_filters} custom business rules")
        self._save_test_results(result, "custom_rules_workflow")

    def _save_test_results(self, result, test_name):
        """Save test results for analysis."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"test_results/{test_name}_{timestamp}.json"

        # Create directory if it doesn't exist
        import os

        os.makedirs("test_results", exist_ok=True)

        # Save results
        with open(filename, "w") as f:
            # Convert non-serializable objects
            serializable_result = self._make_serializable(result)
            json.dump(serializable_result, f, indent=2, default=str)

        print(f"✓ Test results saved to {filename}")

    def _save_performance_metrics(self, metrics):
        """Save performance metrics."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"test_results/performance_{timestamp}.json"

        import os

        os.makedirs("test_results", exist_ok=True)

        with open(filename, "w") as f:
            json.dump(metrics, f, indent=2)

    def _make_serializable(self, obj):
        """Convert object to serializable format."""
        if isinstance(obj, dict):
            return {k: self._make_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._make_serializable(item) for item in obj]
        elif hasattr(obj, "__dict__"):
            return self._make_serializable(obj.__dict__)
        elif isinstance(obj, (datetime,)):
            return obj.isoformat()
        else:
            return obj
