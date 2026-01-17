"""
Supplier Plugin for Semantic Kernel.
Provides tools for supplier analysis and management.
"""

import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function

from ..data_models.supplier_model import (
    CertificationType,
    ComplianceStatus,
    RiskRating,
    Supplier,
    SupplierScore,
)


class SupplierPlugin:
    """
    Plugin for supplier analysis and management operations.
    Integrates with supplier databases and external rating services.
    """

    def __init__(self, kernel: Kernel = None):
        """Initialize Supplier Plugin."""
        self.kernel = kernel
        self.logger = logging.getLogger(__name__)

        # Mock data for demonstration
        self._mock_suppliers = self._create_mock_suppliers()
        self._supplier_ratings = self._create_mock_ratings()

    def _create_mock_suppliers(self) -> Dict[str, Supplier]:
        """Create mock supplier data for demonstration."""
        return {
            "SUP_001": Supplier(
                id="SUP_001",
                supplier_code="AMT-001",
                name="AeroMetals Inc.",
                legal_name="AeroMetals Incorporated",
                country="USA",
                city="Seattle",
                state="WA",
                business_type="manufacturer",
                years_in_business=25,
                certifications=[CertificationType.AS9100, CertificationType.NADCAP],
                compliance_status=ComplianceStatus.COMPLIANT,
                risk_rating=RiskRating.LOW,
                score=SupplierScore(
                    quality_score=Decimal("92.5"),
                    delivery_score=Decimal("88.0"),
                    cost_score=Decimal("85.0"),
                    communication_score=Decimal("90.0"),
                    technical_score=Decimal("94.0"),
                ),
                material_specializations=["titanium", "nickel_alloy", "aluminum"],
                component_specializations=["blades", "discs", "casings"],
                manufacturing_capabilities=["forging", "machining", "heat_treatment"],
                is_preferred=True,
                is_approved=True,
                standard_lead_time_days=45,
            ),
            "SUP_002": Supplier(
                id="SUP_002",
                supplier_code="HTC-002",
                name="HighTemp Components",
                country="Germany",
                city="Munich",
                business_type="specialty_manufacturer",
                years_in_business=18,
                certifications=[
                    CertificationType.AS9100,
                    CertificationType.ISO9001,
                    CertificationType.ITAR,
                ],
                compliance_status=ComplianceStatus.COMPLIANT,
                risk_rating=RiskRating.LOW,
                score=SupplierScore(
                    quality_score=Decimal("95.0"),
                    delivery_score=Decimal("82.0"),
                    cost_score=Decimal("78.0"),
                    communication_score=Decimal("85.0"),
                    technical_score=Decimal("96.0"),
                ),
                material_specializations=["nickel_superalloy", "cobalt_alloy"],
                component_specializations=["discs", "shafts", "nozzles"],
                manufacturing_capabilities=["investment_casting", "machining"],
                is_preferred=True,
                is_approved=True,
                standard_lead_time_days=60,
            ),
            "SUP_003": Supplier(
                id="SUP_003",
                supplier_code="FRC-003",
                name="FastenRight Corp",
                country="USA",
                city="Chicago",
                state="IL",
                business_type="distributor",
                years_in_business=12,
                certifications=[CertificationType.ISO9001],
                compliance_status=ComplianceStatus.COMPLIANT,
                risk_rating=RiskRating.MEDIUM,
                score=SupplierScore(
                    quality_score=Decimal("85.0"),
                    delivery_score=Decimal("95.0"),
                    cost_score=Decimal("92.0"),
                    communication_score=Decimal("88.0"),
                    technical_score=Decimal("80.0"),
                ),
                material_specializations=["steel", "titanium"],
                component_specializations=["fasteners", "bolts", "nuts"],
                is_preferred=False,
                is_approved=True,
                standard_lead_time_days=15,
            ),
            "SUP_004": Supplier(
                id="SUP_004",
                supplier_code="PEC-004",
                name="Precision Electronics",
                country="Japan",
                city="Tokyo",
                business_type="manufacturer",
                years_in_business=8,
                certifications=[CertificationType.AS9100, CertificationType.ISO9001],
                compliance_status=ComplianceStatus.PENDING_REVIEW,
                risk_rating=RiskRating.MEDIUM,
                score=SupplierScore(
                    quality_score=Decimal("88.0"),
                    delivery_score=Decimal("75.0"),
                    cost_score=Decimal("85.0"),
                    communication_score=Decimal("70.0"),
                    technical_score=Decimal("92.0"),
                ),
                material_specializations=["electronics", "sensors"],
                component_specializations=["sensors", "controllers", "actuators"],
                is_preferred=False,
                is_approved=False,
                standard_lead_time_days=30,
            ),
        }

    def _create_mock_ratings(self) -> Dict[str, Dict[str, Any]]:
        """Create mock external ratings for suppliers."""
        return {
            "SUP_001": {
                "duns_number": "123456789",
                "credit_rating": "AA",
                "financial_stability": "strong",
                "market_position": "leader",
                "last_updated": "2024-01-15",
            },
            "SUP_002": {
                "duns_number": "987654321",
                "credit_rating": "A",
                "financial_stability": "stable",
                "market_position": "specialist",
                "last_updated": "2024-01-10",
            },
            "SUP_003": {
                "duns_number": "456789123",
                "credit_rating": "BBB",
                "financial_stability": "stable",
                "market_position": "regional",
                "last_updated": "2023-12-20",
            },
            "SUP_004": {
                "duns_number": "789123456",
                "credit_rating": "BB",
                "financial_stability": "developing",
                "market_position": "emerging",
                "last_updated": "2023-11-30",
            },
        }

    @kernel_function(
        name="analyze_suppliers_for_component",
        description="Analyze and recommend suppliers for a specific component",
    )
    async def analyze_suppliers_for_component(
        self,
        component: Dict[str, Any],
        required_certifications: Optional[List[str]] = None,
        max_suppliers: int = 5,
    ) -> Dict[str, Any]:
        """
        Analyze suppliers for a specific component.

        Args:
            component: Component information (part_number, material, etc.)
            required_certifications: List of required certifications
            max_suppliers: Maximum number of suppliers to return

        Returns:
            Supplier analysis with recommendations
        """
        self.logger.info(
            f"Analyzing suppliers for component: {component.get('part_number')}"
        )

        # Convert required certifications to enum
        cert_enums = []
        if required_certifications:
            for cert in required_certifications:
                try:
                    cert_enums.append(CertificationType(cert.lower()))
                except ValueError:
                    self.logger.warning(f"Unknown certification: {cert}")

        component_type = component.get("component_type", "")
        material_type = component.get("material", "")
        quantity = component.get("quantity", 1)

        # Find matching suppliers
        matching_suppliers = []
        for supplier in self._mock_suppliers.values():
            # Check if supplier can supply this component
            can_supply = supplier.can_supply(
                material_type=material_type,
                quantity=quantity,
                required_certifications=cert_enums,
            )

            if can_supply:
                # Calculate suitability score
                suitability_score = self._calculate_suitability_score(
                    supplier, component
                )
                matching_suppliers.append((supplier, suitability_score))

        # Sort by suitability score
        matching_suppliers.sort(key=lambda x: x[1], reverse=True)

        # Prepare results
        suppliers_analysis = []
        for supplier, score in matching_suppliers[:max_suppliers]:
            supplier_info = supplier.to_summary_dict()
            supplier_info["suitability_score"] = float(score)
            supplier_info["lead_time_days"] = supplier.standard_lead_time_days
            supplier_info["can_expedite"] = (
                supplier.expedited_lead_time_days is not None
            )

            # Add external ratings if available
            external_rating = self._supplier_ratings.get(supplier.id)
            if external_rating:
                supplier_info["external_ratings"] = external_rating

            suppliers_analysis.append(supplier_info)

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "component": {
                "part_number": component.get("part_number"),
                "material": material_type,
                "quantity": quantity,
            },
            "total_matching_suppliers": len(matching_suppliers),
            "recommended_suppliers": suppliers_analysis,
            "criteria_used": {
                "material_type": material_type,
                "required_certifications": required_certifications or [],
                "component_type": component_type,
            },
        }

    def _calculate_suitability_score(
        self, supplier: Supplier, component: Dict[str, Any]
    ) -> Decimal:
        """
        Calculate suitability score for a supplier-component match.

        Args:
            supplier: Supplier object
            component: Component information

        Returns:
            Suitability score (0-100)
        """
        # Base score from supplier's overall performance
        base_score = supplier.score.overall_score

        # Adjustments based on specific criteria
        adjustments = Decimal("0.0")

        # Component specialization bonus
        component_type = component.get("component_type", "")
        if component_type in supplier.component_specializations:
            adjustments += Decimal("10.0")

        # Material specialization bonus
        material_type = component.get("material", "")
        if material_type in supplier.material_specializations:
            adjustments += Decimal("8.0")

        # Preferred supplier bonus
        if supplier.is_preferred:
            adjustments += Decimal("5.0")

        # Lead time adjustment (shorter is better)
        lead_time_factor = max(0, 100 - supplier.standard_lead_time_days) / 100
        adjustments += Decimal(str(lead_time_factor * 5))

        # Risk adjustment
        risk_adjustments = {
            RiskRating.LOW: Decimal("5.0"),
            RiskRating.MEDIUM: Decimal("0.0"),
            RiskRating.HIGH: Decimal("-10.0"),
            RiskRating.CRITICAL: Decimal("-20.0"),
        }
        adjustments += risk_adjustments.get(supplier.risk_rating, Decimal("0.0"))

        # Calculate final score (capped at 100)
        final_score = min(Decimal("100.0"), base_score + adjustments)

        return final_score

    @kernel_function(
        name="compare_supplier_quotes",
        description="Compare quotes from multiple suppliers for the same component",
    )
    async def compare_supplier_quotes(
        self, component: Dict[str, Any], quotes: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Compare quotes from multiple suppliers.

        Args:
            component: Component information
            quotes: List of quotes from different suppliers

        Returns:
            Comparison analysis with recommendations
        """
        self.logger.info(f"Comparing {len(quotes)} quotes for component")

        comparison_results = []
        best_value_score = 0
        best_value_quote = None

        for quote in quotes:
            supplier_id = quote.get("supplier_id")
            unit_price = Decimal(str(quote.get("unit_price", 0)))
            lead_time_days = quote.get("lead_time_days", 30)
            quantity = quote.get("quantity", component.get("quantity", 1))

            supplier = self._mock_suppliers.get(supplier_id)
            if not supplier:
                continue

            # Calculate total cost
            total_cost = unit_price * Decimal(str(quantity))

            # Calculate value score (lower cost and shorter lead time is better)
            cost_score = max(0, 100 - (float(unit_price) * 10))  # Simplified
            lead_time_score = max(0, 100 - lead_time_days)

            # Weighted value score
            value_score = (cost_score * 0.6) + (lead_time_score * 0.4)

            # Quality and reliability adjustment
            quality_adjustment = float(supplier.score.quality_score) * 0.5
            delivery_adjustment = float(supplier.score.delivery_score) * 0.3
            reliability_adjustment = quality_adjustment + delivery_adjustment

            final_score = value_score + reliability_adjustment

            quote_analysis = {
                "supplier_id": supplier_id,
                "supplier_name": supplier.name,
                "supplier_code": supplier.supplier_code,
                "unit_price": float(unit_price),
                "total_cost": float(total_cost),
                "lead_time_days": lead_time_days,
                "quantity": quantity,
                "value_score": value_score,
                "reliability_adjustment": reliability_adjustment,
                "final_score": final_score,
                "supplier_grade": supplier.score.grade,
                "compliance_status": supplier.compliance_status.value,
                "risk_rating": supplier.risk_rating.value,
            }

            comparison_results.append(quote_analysis)

            # Track best value
            if final_score > best_value_score:
                best_value_score = final_score
                best_value_quote = quote_analysis

        # Sort by final score
        comparison_results.sort(key=lambda x: x["final_score"], reverse=True)

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "component": component,
            "total_quotes": len(comparison_results),
            "comparison_results": comparison_results,
            "recommendation": {
                "best_value": best_value_quote,
                "reasoning": "Highest combined score considering price, lead time, and supplier reliability",
            },
            "metrics_used": {
                "cost_weight": 0.6,
                "lead_time_weight": 0.4,
                "quality_weight": 0.5,
                "delivery_weight": 0.3,
            },
        }

    @kernel_function(
        name="get_supplier_performance",
        description="Get performance metrics for specific suppliers",
    )
    async def get_supplier_performance(
        self, supplier_ids: List[str], timeframe_days: int = 90
    ) -> Dict[str, Any]:
        """
        Get performance metrics for suppliers.

        Args:
            supplier_ids: List of supplier IDs to analyze
            timeframe_days: Timeframe for performance analysis

        Returns:
            Performance metrics for each supplier
        """
        self.logger.info(f"Getting performance for {len(supplier_ids)} suppliers")

        performance_data = {}
        all_suppliers = []

        for supplier_id in supplier_ids:
            supplier = self._mock_suppliers.get(supplier_id)
            if not supplier:
                performance_data[supplier_id] = {
                    "found": False,
                    "message": f"Supplier {supplier_id} not found",
                }
                continue

            # Simulate historical performance data
            historical_data = self._simulate_historical_performance(
                supplier_id, timeframe_days
            )

            supplier_performance = {
                "supplier_id": supplier_id,
                "supplier_name": supplier.name,
                "overall_score": float(supplier.score.overall_score),
                "grade": supplier.score.grade,
                "performance_tier": supplier.performance_tier,
                "on_time_delivery_rate": float(supplier.on_time_delivery_rate),
                "quality_acceptance_rate": float(supplier.quality_acceptance_rate),
                "total_orders": supplier.total_orders,
                "completed_orders": supplier.completed_orders,
                "compliance_status": supplier.compliance_status.value,
                "risk_rating": supplier.risk_rating.value,
                "historical_data": historical_data,
                "recommendations": self._generate_performance_recommendations(supplier),
            }

            # Add external ratings if available
            external_rating = self._supplier_ratings.get(supplier_id)
            if external_rating:
                supplier_performance["external_ratings"] = external_rating

            performance_data[supplier_id] = supplier_performance
            all_suppliers.append(supplier_performance)

        # Calculate summary statistics
        if all_suppliers:
            avg_score = sum(s["overall_score"] for s in all_suppliers) / len(
                all_suppliers
            )
            avg_delivery = sum(s["on_time_delivery_rate"] for s in all_suppliers) / len(
                all_suppliers
            )
        else:
            avg_score = avg_delivery = 0.0

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "timeframe_days": timeframe_days,
            "supplier_count": len(all_suppliers),
            "average_score": avg_score,
            "average_delivery_rate": avg_delivery,
            "performance_data": performance_data,
            "summary": {
                "premium_suppliers": [
                    s for s in all_suppliers if s["overall_score"] >= 85
                ],
                "standard_suppliers": [
                    s for s in all_suppliers if 70 <= s["overall_score"] < 85
                ],
                "monitored_suppliers": [
                    s for s in all_suppliers if s["overall_score"] < 70
                ],
            },
        }

    def _simulate_historical_performance(
        self, supplier_id: str, timeframe_days: int
    ) -> Dict[str, Any]:
        """Simulate historical performance data."""
        # In a real system, this would query a database
        import hashlib
        import random


        days = min(timeframe_days, 365)

        # Generate random but consistent performance data
        # Use stable seed based on supplier_id for reproducible mock data
        seed = int(hashlib.md5(supplier_id.encode()).hexdigest(), 16) & 0xFFFFFFFF
        random.seed(seed)

        return {
            "delivery_timeliness": [random.randint(85, 100) for _ in range(days // 7)],
            "quality_scores": [random.randint(88, 98) for _ in range(days // 7)],
            "cost_variance": [random.uniform(-0.05, 0.05) for _ in range(days // 30)],
            "order_volumes": [random.randint(5, 50) for _ in range(days // 30)],
        }

    def _generate_performance_recommendations(self, supplier: Supplier) -> List[str]:
        """Generate recommendations based on supplier performance."""
        recommendations = []

        overall_score = float(supplier.score.overall_score)

        if overall_score >= 85:
            recommendations.append(
                "Consider increasing order volume with this supplier"
            )
            recommendations.append("Explore strategic partnership opportunities")
        elif overall_score >= 70:
            recommendations.append("Monitor performance monthly")
            recommendations.append("Consider for standard procurement needs")
        else:
            recommendations.append("Increase monitoring frequency to weekly")
            recommendations.append("Consider finding alternative suppliers")
            recommendations.append("Review quality assurance processes")

        if float(supplier.score.delivery_score) < 80:
            recommendations.append("Work with supplier to improve delivery reliability")

        if float(supplier.score.quality_score) < 85:
            recommendations.append("Implement additional quality inspections")

        if supplier.risk_rating in [RiskRating.HIGH, RiskRating.CRITICAL]:
            recommendations.append("Develop risk mitigation plan")
            recommendations.append("Diversify supplier base for critical components")

        return recommendations

    @kernel_function(
        name="evaluate_supplier_risk", description="Evaluate risk factors for suppliers"
    )
    async def evaluate_supplier_risk(self, supplier_ids: List[str]) -> Dict[str, Any]:
        """
        Evaluate risk factors for multiple suppliers.

        Args:
            supplier_ids: List of supplier IDs to evaluate

        Returns:
            Risk assessment for each supplier
        """
        self.logger.info(f"Evaluating risk for {len(supplier_ids)} suppliers")

        risk_assessments = {}

        for supplier_id in supplier_ids:
            supplier = self._mock_suppliers.get(supplier_id)
            if not supplier:
                risk_assessments[supplier_id] = {
                    "found": False,
                    "message": f"Supplier {supplier_id} not found",
                }
                continue

            # Calculate risk score
            risk_score = self._calculate_risk_score(supplier)

            # Identify risk factors
            risk_factors = self._identify_risk_factors(supplier)

            # Generate mitigation strategies
            mitigation_strategies = self._generate_mitigation_strategies(
                supplier, risk_factors
            )

            risk_assessments[supplier_id] = {
                "supplier_id": supplier_id,
                "supplier_name": supplier.name,
                "risk_score": risk_score,
                "risk_level": self._determine_risk_level(risk_score),
                "risk_factors": risk_factors,
                "mitigation_strategies": mitigation_strategies,
                "external_risk_data": self._supplier_ratings.get(supplier_id, {}),
            }

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "risk_assessments": risk_assessments,
            "summary": {
                "high_risk": [
                    s
                    for s in risk_assessments.values()
                    if isinstance(s, dict) and s.get("risk_level") == "high"
                ],
                "medium_risk": [
                    s
                    for s in risk_assessments.values()
                    if isinstance(s, dict) and s.get("risk_level") == "medium"
                ],
                "low_risk": [
                    s
                    for s in risk_assessments.values()
                    if isinstance(s, dict) and s.get("risk_level") == "low"
                ],
            },
        }

    def _calculate_risk_score(self, supplier: Supplier) -> float:
        """Calculate comprehensive risk score for a supplier."""
        # Base risk from supplier's risk rating
        base_risk = {
            RiskRating.LOW: 20,
            RiskRating.MEDIUM: 50,
            RiskRating.HIGH: 75,
            RiskRating.CRITICAL: 90,
        }.get(supplier.risk_rating, 50)

        # Adjust based on performance scores
        performance_adjustment = (100 - float(supplier.score.overall_score)) * 0.3

        # Adjust based on compliance status
        compliance_adjustment = {
            ComplianceStatus.COMPLIANT: -10,
            ComplianceStatus.PENDING_REVIEW: 20,
            ComplianceStatus.NON_COMPLIANT: 50,
            ComplianceStatus.SUSPENDED: 80,
            ComplianceStatus.BLACKLISTED: 100,
        }.get(supplier.compliance_status, 0)

        # Adjust based on years in business
        if supplier.years_in_business:
            if supplier.years_in_business < 3:
                stability_adjustment = 30
            elif supplier.years_in_business < 5:
                stability_adjustment = 15
            else:
                stability_adjustment = -5
        else:
            stability_adjustment = 25

        # Calculate final risk score
        risk_score = (
            base_risk
            + performance_adjustment
            + compliance_adjustment
            + stability_adjustment
        )

        return min(100, max(0, risk_score))

    def _identify_risk_factors(self, supplier: Supplier) -> List[Dict[str, Any]]:
        """Identify specific risk factors for a supplier."""
        risk_factors = []

        # Performance risks
        if float(supplier.score.delivery_score) < 80:
            risk_factors.append(
                {
                    "category": "performance",
                    "factor": "Delivery reliability",
                    "severity": "medium",
                    "description": f"Delivery score: {float(supplier.score.delivery_score):.1f}",
                }
            )

        if float(supplier.score.quality_score) < 85:
            risk_factors.append(
                {
                    "category": "quality",
                    "factor": "Quality consistency",
                    "severity": "high",
                    "description": f"Quality score: {float(supplier.score.quality_score):.1f}",
                }
            )

        # Compliance risks
        if supplier.compliance_status != ComplianceStatus.COMPLIANT:
            risk_factors.append(
                {
                    "category": "compliance",
                    "factor": "Compliance status",
                    "severity": (
                        "high"
                        if supplier.compliance_status
                        in [ComplianceStatus.NON_COMPLIANT, ComplianceStatus.SUSPENDED]
                        else "medium"
                    ),
                    "description": f"Status: {supplier.compliance_status.value}",
                }
            )

        # Financial risks
        external_rating = self._supplier_ratings.get(supplier.id, {})
        credit_rating = external_rating.get("credit_rating", "")
        if credit_rating in ["BB", "B", "CCC", "CC", "C"]:
            risk_factors.append(
                {
                    "category": "financial",
                    "factor": "Credit rating",
                    "severity": "medium",
                    "description": f"Credit rating: {credit_rating}",
                }
            )

        # Geographic risks
        if supplier.country not in ["USA", "Canada", "Germany", "UK", "Japan"]:
            risk_factors.append(
                {
                    "category": "geographic",
                    "factor": "Location",
                    "severity": "low",
                    "description": f"Country: {supplier.country}",
                }
            )

        return risk_factors

    def _generate_mitigation_strategies(
        self, supplier: Supplier, risk_factors: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate mitigation strategies based on risk factors."""
        strategies = []

        for factor in risk_factors:
            if (
                factor["category"] == "performance"
                and factor["factor"] == "Delivery reliability"
            ):
                strategies.append("Implement delivery performance penalties/incentives")
                strategies.append("Require more frequent status updates")

            if (
                factor["category"] == "quality"
                and factor["factor"] == "Quality consistency"
            ):
                strategies.append("Increase inspection frequency")
                strategies.append("Implement supplier quality improvement program")

            if factor["category"] == "compliance":
                strategies.append("Schedule compliance review")
                strategies.append("Require corrective action plan")

            if factor["category"] == "financial":
                strategies.append("Monitor financial health quarterly")
                strategies.append("Consider staggered payments")

        # General strategies based on risk level
        risk_score = self._calculate_risk_score(supplier)
        if risk_score > 70:
            strategies.append("Develop and maintain alternative supplier sources")
            strategies.append("Increase inventory buffer for critical components")
            strategies.append("Regular executive review of supplier relationship")

        return list(set(strategies))  # Remove duplicates

    def _determine_risk_level(self, risk_score: float) -> str:
        """Determine risk level based on score."""
        if risk_score >= 70:
            return "high"
        elif risk_score >= 40:
            return "medium"
        else:
            return "low"
