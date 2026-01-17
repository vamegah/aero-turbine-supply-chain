"""
Basic Supply Chain Workflow Example
Demonstrates a complete supply chain workflow using the agentic system
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent.parent))

from src.data_models.schemas import SupplyChainRequest
from src.workflows.supply_chain_orchestrator import SupplyChainOrchestrator


async def run_basic_workflow():
    """Run a basic turbine blade supply chain workflow"""

    # Initialize orchestrator
    orchestrator = SupplyChainOrchestrator()

    # Create supply chain request
    request = SupplyChainRequest(
        product_id="TB-787-001",
        product_name="Turbine Blade - High Pressure Stage",
        quantity=50,
        priority="high",
        project_code="AERO-787-XWB",
        requirements={
            "material": "Nickel-based superalloy",
            "tolerance": "±0.005mm",
            "certification": ["AS9100", "NADCAP"],
            "delivery_date": "2024-12-15",
        },
    )

    print("🚀 Starting AeroTurbine Supply Chain Workflow")
    print(f"📦 Product: {request.product_name}")
    print(f"🔢 Quantity: {request.quantity}")
    print("─" * 50)

    # Execute workflow
    result = await orchestrator.execute_workflow(request)

    # Display results
    print("\n✅ Workflow Completed Successfully!")
    print("\n📊 Results Summary:")
    print(f"   • BOM Generated: {len(result.bom.components)} components")
    print(f"   • Inventory Status: {result.inventory_status}")
    print(f"   • Suppliers Analyzed: {len(result.supplier_analysis)}")
    print(f"   • Purchase Orders Created: {len(result.purchase_orders)}")
    print(f"   • Total Estimated Cost: ${result.total_cost:,.2f}")
    print(f"   • Estimated Delivery: {result.estimated_delivery}")

    # Save detailed report
    output_path = Path("workflow_results") / f"{request.product_id}_report.json"
    output_path.parent.mkdir(exist_ok=True)

    with open(output_path, "w") as f:
        json.dump(result.dict(), f, indent=2, default=str)

    print(f"\n📄 Detailed report saved to: {output_path}")

    return result


async def run_batch_workflow():
    """Run multiple products through supply chain workflow"""

    products = [
        SupplyChainRequest(
            product_id=f"TB-{i:03d}",
            product_name=f"Turbine Component {i}",
            quantity=10 + i * 5,
            priority="medium",
            project_code="BATCH-PROD-001",
        )
        for i in range(1, 6)
    ]

    print("🏭 Running Batch Supply Chain Workflow")
    print(f"📋 Processing {len(products)} products in parallel")

    orchestrator = SupplyChainOrchestrator()
    results = await asyncio.gather(
        *[orchestrator.execute_workflow(product) for product in products]
    )

    print(f"\n✅ Batch completed: {len(results)} products processed")

    return results


if __name__ == "__main__":
    # Run basic workflow
    result = asyncio.run(run_basic_workflow())
