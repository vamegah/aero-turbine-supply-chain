import asyncio
import json

from src.workflows.supply_chain_orchestrator import SupplyChainOrchestrator


async def main():
    orch = SupplyChainOrchestrator()
    await orch.initialize_with_mocks()
    product_spec = {
        "product_name": "Advanced Turbine Nozzle",
        "model": "TN-777X",
        "quantity": 50,
        "components": [
            {"name": "Rare Earth Magnet", "quantity": 100},
            {"name": "Carbon Composite Sheet", "quantity": 200},
        ],
    }
    res = await orch.orchestrate_workflow(product_spec)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
