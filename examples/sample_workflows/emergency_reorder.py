"""
Emergency Reorder Workflow
Demonstrates high-priority reorder with expedited processing
"""

from datetime import datetime, timedelta

from src.data_models.schemas import SupplyChainRequest
from src.workflows.supply_chain_orchestrator import SupplyChainOrchestrator


async def emergency_reorder():
    """Handle emergency reorder scenario"""

    orchestrator = SupplyChainOrchestrator()

    request = SupplyChainRequest(
        product_id="EMERG-001",
        product_name="Emergency Turbine Seal",
        quantity=25,
        priority="critical",
        urgency_reason="AOG (Aircraft on Ground)",
        required_date=datetime.now() + timedelta(days=3),
        requirements={
            "expedited_shipping": True,
            "quality_override": True,
            "cost_ceiling": 50000,
            "alternate_suppliers": True,
        },
    )

    print("🚨 EMERGENCY REORDER WORKFLOW")
    print("⚠️  AOG Situation - Expedited Processing")

    # Enable emergency mode
    orchestrator.enable_emergency_mode()

    result = await orchestrator.execute_workflow(request)

    if result.success:
        print("\n✅ Emergency reorder processed!")
        print(f"   • PO Numbers: {[po.po_number for po in result.purchase_orders]}")
        print("   • Expedited Shipping: Confirmed")
        print(f"   • ETA: {result.estimated_delivery}")
    else:
        print(f"\n❌ Emergency reorder failed: {result.error_message}")

    return result
