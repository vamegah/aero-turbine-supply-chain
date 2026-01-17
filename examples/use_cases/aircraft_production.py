"""
Aircraft Production Use Case
Complete workflow for aircraft turbine production
"""


class AircraftProductionUseCase:
    """Manages end-to-end aircraft production supply chain"""

    def __init__(self, aircraft_model="787-9", production_rate=10):
        self.aircraft_model = aircraft_model
        self.production_rate = production_rate
        self.components = {
            "turbine_blades": {
                "high_pressure": 72,
                "low_pressure": 94,
                "fan_blades": 22,
            },
            "seals": {"carbon_seals": 48, "labyrinth_seals": 120},
            "fasteners": {"bolts": 2400, "nuts": 2400, "washers": 1200},
        }

    async def calculate_monthly_requirements(self):
        """Calculate monthly component requirements"""
        from src.agents.bom_generator_agent import BOMGeneratorAgent

        _bom_agent = BOMGeneratorAgent()

        monthly_requirements = {}
        total_components = 0

        for component_type, quantities in self.components.items():
            for subtype, qty_per_aircraft in quantities.items():
                monthly_qty = qty_per_aircraft * self.production_rate
                monthly_requirements[f"{component_type}_{subtype}"] = {
                    "quantity": monthly_qty,
                    "per_aircraft": qty_per_aircraft,
                    "unit": "pieces",
                }
                total_components += monthly_qty

        print(f"✈️ Aircraft Model: {self.aircraft_model}")
        print(f"🏭 Monthly Production: {self.production_rate} aircraft")
        print(f"📦 Total Components/Month: {total_components:,}")

        return monthly_requirements

    async def run_production_scenario(self, scenario="normal"):
        """Run different production scenarios"""

        scenarios = {
            "normal": {"lead_time": 45, "buffer": 0.15},
            "expedited": {"lead_time": 21, "buffer": 0.25},
            "ramp_up": {"production_increase": 1.5, "lead_time": 30},
            "supply_constraint": {"availability": 0.8, "alternate_suppliers": True},
        }

        config = scenarios.get(scenario, scenarios["normal"])

        print(f"\n📈 Running {scenario.upper()} Production Scenario")
        for key, value in config.items():
            print(f"   • {key.replace('_', ' ').title()}: {value}")

        return await self.execute_scenario_workflow(config)

    async def execute_scenario_workflow(self, config):
        """Execute workflow with scenario configuration"""
        from src.workflows.supply_chain_orchestrator import (
            SupplyChainOrchestrator,
            SupplyChainRequest,
        )

        orchestrator = SupplyChainOrchestrator(scenario_config=config)

        # Generate production plan
        requirements = await self.calculate_monthly_requirements()

        results = []
        for component, details in requirements.items():
            request = SupplyChainRequest(
                product_id=f"ACMP-{component.upper()}",
                product_name=f"{component.replace('_', ' ').title()}",
                quantity=details["quantity"],
                priority="high" if config.get("expedited") else "medium",
                project_code=f"AIRCRAFT-{self.aircraft_model}",
                requirements={"scenario": config},
            )

            result = await orchestrator.execute_workflow(request)
            results.append(result)

        return self.analyze_results(results)

    def analyze_results(self, results):
        """Analyze production scenario results"""

        total_cost = sum(r.total_cost for r in results if r.total_cost)
        total_po = sum(len(r.purchase_orders) for r in results)
        avg_lead_time = sum(r.lead_time_days or 0 for r in results) / len(results)

        analysis = {
            "total_cost": total_cost,
            "total_purchase_orders": total_po,
            "average_lead_time_days": avg_lead_time,
            "risk_level": self.calculate_risk_level(results),
            "recommendations": self.generate_recommendations(results),
        }

        return analysis

    def calculate_risk_level(self, results):
        """Calculate supply chain risk level"""
        risk_factors = []

        for result in results:
            if result.inventory_status == "critical":
                risk_factors.append(3)
            elif result.inventory_status == "low":
                risk_factors.append(2)
            elif len(result.supplier_analysis) < 2:
                risk_factors.append(1)

        if not risk_factors:
            return "low"

        avg_risk = sum(risk_factors) / len(risk_factors)

        if avg_risk >= 2.5:
            return "high"
        elif avg_risk >= 1.5:
            return "medium"
        else:
            return "low"

    def generate_recommendations(self, results):
        """Generate production recommendations"""
        recommendations = []

        # Analyze inventory patterns
        low_stock_items = [
            r.product_id for r in results if r.inventory_status in ["low", "critical"]
        ]

        if low_stock_items:
            recommendations.append(
                f"Establish safety stock for: {', '.join(low_stock_items[:3])}"
            )

        # Analyze supplier diversity
        for result in results:
            if len(result.supplier_analysis) < 2:
                recommendations.append(
                    f"Find alternate suppliers for: {result.product_id}"
                )

        # Cost optimization
        high_cost_items = sorted(
            [(r.product_id, r.total_cost or 0) for r in results],
            key=lambda x: x[1],
            reverse=True,
        )[:3]

        if high_cost_items:
            recommendations.append(
                "Review high-cost components for value engineering opportunities"
            )

        return recommendations
