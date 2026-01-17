"""
Supplier Risk Analysis Use Case
Advanced supplier risk assessment and mitigation
"""


class SupplierRiskAnalysis:
    """Analyze and mitigate supplier risks"""

    RISK_CATEGORIES = {
        "financial": ["credit_score", "revenue", "debt_ratio"],
        "operational": ["capacity", "lead_time", "quality_score"],
        "geopolitical": ["country_risk", "trade_restrictions"],
        "compliance": ["certifications", "audit_history", "regulatory_compliance"],
    }

    def __init__(self):
        self.risk_thresholds = {"low": 0.3, "medium": 0.6, "high": 0.8}

    async def analyze_supplier_portfolio(self, suppliers):
        """Analyze portfolio of suppliers"""

        analysis_results = {
            "risk_assessment": {},
            "diversification_score": 0,
            "critical_suppliers": [],
            "mitigation_actions": [],
        }

        # Parallel risk assessment
        from src.workflows.parallelization.concurrent_supplier_analyzer import (
            ConcurrentSupplierAnalyzer,
        )

        analyzer = ConcurrentSupplierAnalyzer()
        risk_scores = await analyzer.assess_suppliers_concurrently(suppliers)

        # Calculate portfolio metrics
        analysis_results["risk_assessment"] = risk_scores
        analysis_results["diversification_score"] = self.calculate_diversification(
            risk_scores
        )
        analysis_results["critical_suppliers"] = self.identify_critical_suppliers(
            risk_scores
        )
        analysis_results["mitigation_actions"] = self.generate_mitigation_plan(
            risk_scores
        )

        return analysis_results

    def calculate_diversification(self, risk_scores):
        """Calculate supplier diversification score"""

        if not risk_scores:
            return 0

        # Count suppliers by region and category
        regions = set()
        categories = set()

        for supplier_id, scores in risk_scores.items():
            if "geographic_region" in scores:
                regions.add(scores["geographic_region"])
            if "primary_category" in scores:
                categories.add(scores["primary_category"])

        region_score = len(regions) / 5  # Normalize to 0-1
        category_score = len(categories) / 3  # Normalize to 0-1

        return region_score * 0.6 + category_score * 0.4

    def identify_critical_suppliers(self, risk_scores):
        """Identify critical single-source or high-risk suppliers"""

        critical = []

        for supplier_id, scores in risk_scores.items():
            overall_risk = scores.get("overall_risk", 0)
            is_single_source = scores.get("is_single_source", False)

            if overall_risk > self.risk_thresholds["high"] or is_single_source:
                critical.append(
                    {
                        "supplier_id": supplier_id,
                        "risk_level": "critical",
                        "reasons": scores.get("risk_factors", []),
                        "impact_score": scores.get("impact_score", 0),
                    }
                )

        return sorted(critical, key=lambda x: x["impact_score"], reverse=True)

    def generate_mitigation_plan(self, risk_scores):
        """Generate risk mitigation plan"""

        mitigations = []

        for supplier_id, scores in risk_scores.items():
            if scores.get("overall_risk", 0) > self.risk_thresholds["medium"]:

                # Generate specific mitigations based on risk factors
                for factor in scores.get("risk_factors", []):
                    mitigation = self.get_mitigation_for_factor(factor, supplier_id)
                    if mitigation:
                        mitigations.append(mitigation)

                # Add contingency planning
                mitigations.append(
                    {
                        "action": f"Develop contingency plan for {supplier_id}",
                        "priority": (
                            "high" if scores["overall_risk"] > 0.7 else "medium"
                        ),
                        "timeline": "30 days",
                        "responsible": "Supply Chain Manager",
                    }
                )

        return mitigations

    def get_mitigation_for_factor(self, risk_factor, supplier_id):
        """Get specific mitigation for risk factor"""

        mitigations_map = {
            "financial_instability": {
                "action": f"Require bank guarantees from {supplier_id}",
                "priority": "high",
                "timeline": "60 days",
            },
            "geographic_concentration": {
                "action": f"Identify alternate suppliers in different region for {supplier_id}",
                "priority": "medium",
                "timeline": "90 days",
            },
            "capacity_constraints": {
                "action": f"Assist {supplier_id} with capacity planning or identify backup",
                "priority": "medium",
                "timeline": "45 days",
            },
            "quality_issues": {
                "action": f"Implement enhanced quality audits for {supplier_id}",
                "priority": "high",
                "timeline": "30 days",
            },
        }

        return mitigations_map.get(risk_factor)

    async def simulate_risk_scenarios(self, suppliers, scenario_type="disruption"):
        """Simulate various risk scenarios"""

        scenarios = {
            "disruption": {
                "description": "Primary supplier disruption",
                "impact": "Production halt",
                "duration": "30 days",
                "recovery_time": "90 days",
            },
            "financial": {
                "description": "Supplier bankruptcy",
                "impact": "Supply chain collapse",
                "duration": "Permanent",
                "recovery_time": "180 days",
            },
            "geopolitical": {
                "description": "Trade embargo",
                "impact": "Import restrictions",
                "duration": "Indefinite",
                "recovery_time": "120 days",
            },
        }

        scenario = scenarios.get(scenario_type, scenarios["disruption"])

        print(f"\n🔮 Simulating {scenario_type.upper()} Scenario")
        print(f"   Description: {scenario['description']}")

        # Run simulation
        from src.agents.supplier_analyzer_agent import SupplierAnalyzerAgent

        agent = SupplierAnalyzerAgent()
        simulation_results = await agent.simulate_scenario(
            suppliers, scenario_type, scenario
        )

        return {
            "scenario": scenario,
            "results": simulation_results,
            "recommendations": self.generate_scenario_recommendations(
                simulation_results
            ),
        }
