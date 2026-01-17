# src/agents/supplier_analyzer_agent.py
"""
Supplier Analyzer Agent implementing Evaluator-Optimizer pattern.
Evaluates suppliers based on multiple criteria
and iteratively optimizes recommendations.
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function

from ..data_models.supplier_model import (
    CostAnalysis,
    PerformanceMetrics,
    RiskAssessment,
    SupplierEvaluation,
)
from .base_agent import AgentConfig, BaseAgent

logger = logging.getLogger(__name__)


class EvaluationCriteria(Enum):
    """Criteria for supplier evaluation."""

    QUALITY = "quality"
    COST = "cost"
    DELIVERY = "delivery"
    COMPLIANCE = "compliance"
    INNOVATION = "innovation"
    SUSTAINABILITY = "sustainability"


@dataclass
class EvaluationWeight:
    """Weight for each evaluation criterion."""

    quality: float = 0.25
    cost: float = 0.20
    delivery: float = 0.25
    compliance: float = 0.15
    innovation: float = 0.10
    sustainability: float = 0.05

    def validate(self):
        """Validate that weights sum to 1.0."""
        total = sum(
            [
                self.quality,
                self.cost,
                self.delivery,
                self.compliance,
                self.innovation,
                self.sustainability,
            ]
        )
        return abs(total - 1.0) < 0.01


class SupplierAnalyzerAgent(BaseAgent):
    """
    Supplier Analyzer Agent specialized in evaluating and optimizing supplier selection.
    Implements the Evaluator-Optimizer pattern for iterative refinement.
    """

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        kernel: Optional[Kernel] = None,
        supplier_database: Optional[Any] = None,
        **kwargs,
    ):
        super().__init__(config, kernel, **kwargs)

        # Supplier data source
        self.supplier_database = supplier_database

        # Evaluation criteria and weights
        self.evaluation_weights = EvaluationWeight()
        self.evaluation_weights.validate()

        # Evaluation models and thresholds
        self.quality_thresholds = self._load_quality_thresholds()
        self.risk_factors = self._load_risk_factors()
        self.compliance_requirements = self._load_compliance_requirements()

        # Optimization parameters
        self.optimization_iterations = 3
        self.improvement_threshold = 0.05  # 5% minimum improvement

        # Supplier performance history
        self.supplier_history: Dict[str, List[Dict]] = {}

        # Evaluation templates
        self.evaluation_templates = self._load_evaluation_templates()

        logger.info(
            "SupplierAnalyzerAgent initialized with evaluator-optimizer pattern"
        )

    def _load_quality_thresholds(self) -> Dict[str, Tuple[float, float]]:
        """Load quality thresholds for different component types."""
        return {
            "critical_aerospace": (95.0, 98.0),  # (minimum, target)
            "structural": (90.0, 95.0),
            "non_structural": (85.0, 90.0),
            "consumables": (80.0, 85.0),
        }

    def _load_risk_factors(self) -> Dict[str, Dict[str, Any]]:
        """Load risk factors and their weights."""
        return {
            "financial_risk": {
                "weight": 0.30,
                "indicators": ["credit_rating", "debt_ratio", "profit_margin"],
            },
            "operational_risk": {
                "weight": 0.25,
                "indicators": [
                    "capacity_utilization",
                    "equipment_age",
                    "employee_turnover",
                ],
            },
            "geopolitical_risk": {
                "weight": 0.20,
                "indicators": [
                    "country_stability",
                    "trade_restrictions",
                    "currency_volatility",
                ],
            },
            "supply_chain_risk": {
                "weight": 0.15,
                "indicators": [
                    "single_source",
                    "lead_time_variability",
                    "transportation_risk",
                ],
            },
            "quality_risk": {
                "weight": 0.10,
                "indicators": ["defect_rate", "certification_status", "audit_findings"],
            },
        }

    def _load_compliance_requirements(self) -> List[Dict[str, Any]]:
        """Load compliance requirements for aerospace suppliers."""
        return [
            {
                "standard": "AS9100",
                "requirement": "Aerospace Quality Management System",
                "mandatory": True,
                "certification_required": True,
            },
            {
                "standard": "NADCAP",
                "requirement": "Special Process Accreditation",
                "mandatory": True,
                "certification_required": True,
            },
            {
                "standard": "ITAR",
                "requirement": "International Traffic in Arms Regulations",
                "mandatory": True,
                "certification_required": False,
            },
            {
                "standard": "REACH",
                "requirement": (
                    "Registration, Evaluation, Authorisation and "
                    "Restriction of Chemicals"
                ),
                "mandatory": True,
                "certification_required": False,
            },
            {
                "standard": "RoHS",
                "requirement": "Restriction of Hazardous Substances",
                "mandatory": True,
                "certification_required": False,
            },
        ]

    def _load_evaluation_templates(self) -> Dict[str, Dict[str, Any]]:
        """Load evaluation templates for different supplier types."""
        return {
            "critical_component": {
                "min_score": 85.0,
                "required_certifications": ["AS9100", "NADCAP"],
                "audit_frequency": "quarterly",
                "performance_review": "monthly",
            },
            "standard_component": {
                "min_score": 75.0,
                "required_certifications": ["AS9100"],
                "audit_frequency": "semi_annual",
                "performance_review": "quarterly",
            },
            "commodity": {
                "min_score": 65.0,
                "required_certifications": [],
                "audit_frequency": "annual",
                "performance_review": "semi_annual",
            },
        }

    async def _execute_internal(self, task: str, **kwargs) -> Dict[str, Any]:
        """
        Execute supplier analysis tasks using evaluator-optimizer pattern.

        Args:
            task: Supplier analysis task
            **kwargs: Additional parameters

        Returns:
            Supplier analysis result
        """
        if task.startswith("evaluate_suppliers"):
            return await self._evaluate_suppliers(**kwargs)
        elif task.startswith("compare_suppliers"):
            return await self._compare_suppliers(**kwargs)
        elif task.startswith("optimize_supplier_selection"):
            return await self._optimize_supplier_selection(**kwargs)
        elif task.startswith("assess_risk"):
            return await self._assess_supplier_risk(**kwargs)
        elif task.startswith("analyze_costs"):
            return await self._analyze_costs(**kwargs)
        else:
            return await self._handle_custom_supplier_task(task, **kwargs)

    async def _evaluate_suppliers(self, **kwargs) -> Dict[str, Any]:
        """
        Evaluate suppliers using evaluator-optimizer pattern.

        Args:
            suppliers: List of supplier data
            component_type: Type of component being sourced
            evaluation_criteria: Specific criteria to evaluate
            optimize: Whether to perform optimization iterations

        Returns:
            Supplier evaluation results
        """
        suppliers_data = kwargs.get("suppliers", [])
        component_type = kwargs.get("component_type", "standard_component")
        criteria = kwargs.get("evaluation_criteria", list(EvaluationCriteria))
        optimize = kwargs.get("optimize", True)

        if not suppliers_data:
            return {"success": False, "error": "No suppliers provided"}

        logger.info(f"Evaluating {len(suppliers_data)} suppliers for {component_type}")

        # Initial evaluation
        initial_evaluations = []
        for supplier_data in suppliers_data:
            evaluation = await self._evaluate_single_supplier(
                supplier_data, component_type, criteria
            )
            initial_evaluations.append(evaluation)

        # Sort by overall score
        initial_evaluations.sort(key=lambda x: x.overall_score, reverse=True)

        result = {
            "iteration": 1,
            "evaluations": [eval.dict() for eval in initial_evaluations],
            "top_supplier": (
                initial_evaluations[0].dict() if initial_evaluations else None
            ),
            "average_score": (
                sum(e.overall_score for e in initial_evaluations)
                / len(initial_evaluations)
                if initial_evaluations
                else 0
            ),
            "optimization_performed": False,
        }

        # Perform optimization iterations if requested
        if optimize and len(suppliers_data) > 1:
            optimized_result = await self._perform_optimization_iterations(
                initial_evaluations, component_type, criteria
            )
            result.update(optimized_result)
            result["optimization_performed"] = True

        return {
            "success": True,
            "data": result,
            "metadata": {
                "component_type": component_type,
                "evaluation_criteria": [c.value for c in criteria],
                "optimization_iterations": (
                    self.optimization_iterations if optimize else 0
                ),
            },
        }

    async def _evaluate_single_supplier(
        self,
        supplier_data: Dict[str, Any],
        component_type: str,
        criteria: List[EvaluationCriteria],
    ) -> SupplierEvaluation:
        """
        Evaluate a single supplier across all criteria.

        Args:
            supplier_data: Supplier information
            component_type: Type of component
            criteria: Evaluation criteria to apply

        Returns:
            SupplierEvaluation object
        """
        supplier_id = supplier_data.get("id", "unknown")
        supplier_name = supplier_data.get("name", "Unknown Supplier")

        logger.debug(f"Evaluating supplier: {supplier_name}")

        # Initialize scores
        scores = {}
        details = {}

        # Evaluate each criterion
        for criterion in criteria:
            if criterion == EvaluationCriteria.QUALITY:
                score, detail = await self._evaluate_quality(
                    supplier_data, component_type
                )
                scores["quality"] = score
                details["quality"] = detail
            elif criterion == EvaluationCriteria.COST:
                score, detail = await self._evaluate_cost(supplier_data, component_type)
                scores["cost"] = score
                details["cost"] = detail
            elif criterion == EvaluationCriteria.DELIVERY:
                score, detail = await self._evaluate_delivery(
                    supplier_data, component_type
                )
                scores["delivery"] = score
                details["delivery"] = detail
            elif criterion == EvaluationCriteria.COMPLIANCE:
                score, detail = await self._evaluate_compliance(
                    supplier_data, component_type
                )
                scores["compliance"] = score
                details["compliance"] = detail
            elif criterion == EvaluationCriteria.INNOVATION:
                score, detail = await self._evaluate_innovation(
                    supplier_data, component_type
                )
                scores["innovation"] = score
                details["innovation"] = detail
            elif criterion == EvaluationCriteria.SUSTAINABILITY:
                score, detail = await self._evaluate_sustainability(
                    supplier_data, component_type
                )
                scores["sustainability"] = score
                details["sustainability"] = detail

        # Calculate weighted overall score
        overall_score = self._calculate_weighted_score(scores)

        # Create performance metrics
        performance_metrics = PerformanceMetrics(
            on_time_delivery=details.get("delivery", {}).get("on_time_rate", 0),
            quality_acceptance_rate=details.get("quality", {}).get(
                "acceptance_rate", 0
            ),
            cost_variance=details.get("cost", {}).get("price_variance", 0),
            response_time=details.get("delivery", {}).get("avg_response_time", 0),
        )

        # Create risk assessment
        risk_assessment = await self._assess_single_supplier_risk(supplier_data, scores)

        # Create cost analysis
        cost_analysis = await self._analyze_single_supplier_cost(
            supplier_data, scores.get("cost", 0)
        )

        # Create supplier evaluation
        evaluation = SupplierEvaluation(
            supplier_id=supplier_id,
            supplier_name=supplier_name,
            component_type=component_type,
            overall_score=overall_score,
            category_scores=scores,
            score_details=details,
            performance_metrics=performance_metrics,
            risk_assessment=risk_assessment,
            cost_analysis=cost_analysis,
            evaluation_date=datetime.now().isoformat(),
            evaluator=self.config.name,
            recommendations=await self._generate_supplier_recommendations(
                scores, overall_score, component_type
            ),
        )

        # Store in history
        await self._store_evaluation_history(supplier_id, evaluation)

        return evaluation

    async def _evaluate_quality(
        self, supplier_data: Dict[str, Any], component_type: str
    ) -> Tuple[float, Dict[str, Any]]:
        """Evaluate supplier quality performance."""
        # Extract quality metrics
        defect_rate = supplier_data.get("quality_metrics", {}).get("defect_rate", 0.05)
        scrap_rate = supplier_data.get("quality_metrics", {}).get("scrap_rate", 0.02)
        return_rate = supplier_data.get("quality_metrics", {}).get("return_rate", 0.01)
        certifications = supplier_data.get("certifications", [])

        # Calculate quality score
        base_score = 100.0

        # Penalties based on metrics
        penalty_defect = defect_rate * 100 * 5  # 5 points per % defect
        penalty_scrap = scrap_rate * 100 * 3  # 3 points per % scrap
        penalty_return = return_rate * 100 * 4  # 4 points per % return

        # Bonus for certifications
        bonus_cert = 0
        if "AS9100" in certifications:
            bonus_cert += 15
        if "NADCAP" in certifications:
            bonus_cert += 20
        if "ISO9001" in certifications:
            bonus_cert += 10

        # Calculate final score
        quality_score = max(
            0,
            min(
                100,
                base_score
                - penalty_defect
                - penalty_scrap
                - penalty_return
                + bonus_cert,
            ),
        )

        # Get quality thresholds for component type
        min_threshold, target_threshold = self.quality_thresholds.get(
            component_type, (80.0, 85.0)
        )

        details = {
            "defect_rate": defect_rate,
            "scrap_rate": scrap_rate,
            "return_rate": return_rate,
            "certifications": certifications,
            "certification_bonus": bonus_cert,
            "penalties": {
                "defect": penalty_defect,
                "scrap": penalty_scrap,
                "return": penalty_return,
            },
            "acceptance_rate": 100 - (defect_rate * 100),
            "meets_minimum": quality_score >= min_threshold,
            "meets_target": quality_score >= target_threshold,
        }

        return quality_score, details

    async def _evaluate_cost(
        self, supplier_data: Dict[str, Any], component_type: str
    ) -> Tuple[float, Dict[str, Any]]:
        """Evaluate supplier cost competitiveness."""
        # Extract cost metrics
        unit_price = supplier_data.get("pricing", {}).get("unit_price", 0)
        market_price = supplier_data.get("pricing", {}).get(
            "market_price", unit_price * 1.2
        )
        volume_discount = supplier_data.get("pricing", {}).get("volume_discount", 0)
        payment_terms = supplier_data.get("pricing", {}).get("payment_terms", 30)
        incoterms = supplier_data.get("pricing", {}).get("incoterms", "EXW")

        # Calculate cost score
        price_ratio = None
        # If market_price is missing or zero, use a conservative fallback for labeling
        fallback_market = market_price if market_price and market_price > 0 else 50.0

        # Score based on price competitiveness (lower is better)
        price_ratio = unit_price / fallback_market if fallback_market > 0 else None

        if market_price == 0:
            # Default base score when explicit market price not provided
            cost_score = 50.0
        else:
            if price_ratio is None:
                cost_score = 50.0
            elif price_ratio <= 0.8:
                cost_score = 95.0
            elif price_ratio <= 0.95:
                cost_score = 80.0
            elif price_ratio <= 1.1:
                cost_score = 65.0
            elif price_ratio <= 1.25:
                cost_score = 50.0
            else:
                cost_score = 30.0

        # Adjust for volume discount
        discount_adjustment = volume_discount * 2  # 2 points per % discount
        cost_score = min(100, cost_score + discount_adjustment)

        # Adjust for payment terms
        if payment_terms <= 30:
            cost_score += 5

        # Adjust for incoterms
        incoterms_bonus = {"EXW": 0, "FCA": 2, "FOB": 5, "CIF": 8, "DDP": 10}
        cost_score += incoterms_bonus.get(incoterms, 0)

        # Ensure score is within bounds
        cost_score = max(0, min(100, cost_score))

        details = {
            "unit_price": unit_price,
            "market_price": market_price,
            "price_ratio": price_ratio,
            "volume_discount": volume_discount,
            "payment_terms": payment_terms,
            "incoterms": incoterms,
            "price_variance": (
                ((unit_price - market_price) / market_price * 100)
                if market_price > 0
                else 0
            ),
            "cost_competitiveness": (
                (
                    "excellent"
                    if price_ratio is not None and price_ratio <= 0.8
                    else None
                )
                or (
                    "competitive"
                    if price_ratio is not None and price_ratio <= 0.95
                    else None
                )
                or (
                    "average"
                    if price_ratio is not None and price_ratio <= 1.1
                    else None
                )
                or ("high" if price_ratio is not None and price_ratio <= 1.25 else None)
                or ("very_high" if price_ratio is not None else None)
            ),
        }

        return cost_score, details

    async def _evaluate_delivery(
        self, supplier_data: Dict[str, Any], component_type: str
    ) -> Tuple[float, Dict[str, Any]]:
        """Evaluate supplier delivery performance."""
        # Extract delivery metrics
        on_time_rate = supplier_data.get("delivery_metrics", {}).get(
            "on_time_rate", 0.85
        )
        lead_time = supplier_data.get("delivery_metrics", {}).get("lead_time_days", 30)
        lead_time_variability = supplier_data.get("delivery_metrics", {}).get(
            "lead_time_variability", 0.15
        )
        capacity = supplier_data.get("delivery_metrics", {}).get("capacity", 1000)
        capacity_utilization = supplier_data.get("delivery_metrics", {}).get(
            "capacity_utilization", 0.70
        )

        # Calculate delivery score
        delivery_score = on_time_rate * 100  # Base score from on-time rate

        # Adjust for lead time
        lead_time_adjustment = 0
        if lead_time <= 14:
            lead_time_adjustment = 15  # Excellent lead time
        elif lead_time <= 30:
            lead_time_adjustment = 10
        elif lead_time <= 60:
            lead_time_adjustment = 5
        elif lead_time <= 90:
            lead_time_adjustment = 0
        else:
            lead_time_adjustment = -10  # Penalty for long lead time

        delivery_score += lead_time_adjustment

        # Adjust for lead time variability
        variability_penalty = (
            lead_time_variability * 100 * 2
        )  # 2 points per % variability
        delivery_score -= variability_penalty

        # Adjust for capacity
        if capacity >= 10000:
            delivery_score += 10  # Large capacity
        elif capacity >= 5000:
            delivery_score += 5  # Medium capacity

        # Adjust for capacity utilization
        if capacity_utilization <= 0.8:
            delivery_score += 5  # Has available capacity
        elif capacity_utilization >= 0.95:
            delivery_score -= 10  # Highly utilized, risk of delays

        # Ensure score is within bounds
        delivery_score = max(0, min(100, delivery_score))

        details = {
            "on_time_rate": on_time_rate,
            "lead_time_days": lead_time,
            "lead_time_variability": lead_time_variability,
            "capacity": capacity,
            "capacity_utilization": capacity_utilization,
            "lead_time_adjustment": lead_time_adjustment,
            "variability_penalty": variability_penalty,
            "available_capacity": capacity * (1 - capacity_utilization),
            "avg_response_time": supplier_data.get("delivery_metrics", {}).get(
                "response_time_hours", 24
            ),
        }

        return delivery_score, details

    async def _evaluate_compliance(
        self, supplier_data: Dict[str, Any], component_type: str
    ) -> Tuple[float, Dict[str, Any]]:
        """Evaluate supplier compliance and certifications."""
        certifications = supplier_data.get("compliance", {}).get("certifications", [])
        audit_history = supplier_data.get("compliance", {}).get("audit_history", [])
        regulatory_compliance = supplier_data.get("compliance", {}).get(
            "regulatory", {}
        )

        # Baseline compliance score
        compliance_score = 0

        # Mandatory certifications for aerospace
        mandatory_certs = ["AS9100", "NADCAP"]
        for cert in mandatory_certs:
            if cert in certifications:
                compliance_score += 25  # 25 points for each mandatory cert

        # Check other relevant certifications
        other_certs = ["ISO9001", "ISO14001", "ISO45001", "IATF16949"]
        for cert in other_certs:
            if cert in certifications:
                compliance_score += 10  # 10 points for other certs

        # Evaluate audit history
        if audit_history:
            recent_audits = [
                a
                for a in audit_history
                if datetime.now() - datetime.fromisoformat(a.get("date", "2000-01-01"))
                < timedelta(days=365)
            ]

            if recent_audits:
                # Check audit results
                passed_audits = sum(
                    1 for a in recent_audits if a.get("result") == "pass"
                )
                audit_pass_rate = (
                    (passed_audits / len(recent_audits))
                    if len(recent_audits) > 0
                    else 0
                )
                compliance_score += (
                    audit_pass_rate * 20
                )  # Up to 20 points for audit performance

        # Check regulatory compliance
        regulatory_score = 0
        for reg, status in regulatory_compliance.items():
            if status == "compliant":
                regulatory_score += 5

        compliance_score += min(30, regulatory_score)  # Cap at 30 points

        # Ensure score is within bounds
        compliance_score = max(0, min(100, compliance_score))

        details = {
            "certifications": certifications,
            "mandatory_certifications_present": all(
                cert in certifications for cert in mandatory_certs
            ),
            "audit_history": audit_history,
            "regulatory_compliance": regulatory_compliance,
            "compliance_gaps": await self._identify_compliance_gaps(
                certifications, component_type
            ),
        }

        return compliance_score, details

    async def _evaluate_innovation(
        self, supplier_data: Dict[str, Any], component_type: str
    ) -> Tuple[float, Dict[str, Any]]:
        """Evaluate supplier innovation capability."""
        rnd_investment = supplier_data.get("innovation_metrics", {}).get(
            "rnd_investment_percent", 0
        )
        patents = supplier_data.get("innovation_metrics", {}).get("patents", 0)
        new_products = supplier_data.get("innovation_metrics", {}).get(
            "new_products_last_year", 0
        )
        technology_readiness = supplier_data.get("innovation_metrics", {}).get(
            "technology_readiness_level", 1
        )

        # Calculate innovation score
        innovation_score = 0

        # R&D investment score
        if rnd_investment >= 10:
            innovation_score += 40  # High R&D investment
        elif rnd_investment >= 5:
            innovation_score += 25
        elif rnd_investment >= 2:
            innovation_score += 15
        elif rnd_investment > 0:
            innovation_score += 5

        # Patents score
        if patents >= 50:
            innovation_score += 30  # Very innovative
        elif patents >= 20:
            innovation_score += 20
        elif patents >= 5:
            innovation_score += 10

        # New products score
        if new_products >= 10:
            innovation_score += 20
        elif new_products >= 5:
            innovation_score += 15
        elif new_products >= 2:
            innovation_score += 10
        elif new_products >= 1:
            innovation_score += 5

        # Technology readiness score
        trl_score = (technology_readiness - 1) * 12.5  # Scale 1-9 to 0-100
        innovation_score += trl_score

        # Cap the score
        innovation_score = min(100, innovation_score)

        details = {
            "rnd_investment_percent": rnd_investment,
            "patents": patents,
            "new_products_last_year": new_products,
            "technology_readiness_level": technology_readiness,
            "innovation_capability": (
                "high"
                if innovation_score >= 70
                else "medium" if innovation_score >= 40 else "low"
            ),
        }

        return innovation_score, details

    async def _evaluate_sustainability(
        self, supplier_data: Dict[str, Any], component_type: str
    ) -> Tuple[float, Dict[str, Any]]:
        """Evaluate supplier sustainability practices."""
        sustainability_certs = supplier_data.get("sustainability", {}).get(
            "certifications", []
        )
        carbon_footprint = supplier_data.get("sustainability", {}).get(
            "carbon_footprint", 0
        )
        energy_efficiency = supplier_data.get("sustainability", {}).get(
            "energy_efficiency_score", 0
        )
        waste_reduction = supplier_data.get("sustainability", {}).get(
            "waste_reduction_percent", 0
        )
        water_management = supplier_data.get("sustainability", {}).get(
            "water_management_score", 0
        )

        # Calculate sustainability score
        sustainability_score = 0

        # Certification bonuses
        cert_bonuses = {
            "ISO14001": 25,
            "ISO50001": 20,
            "LEED": 15,
            "B_Corp": 20,
            "Carbon_Neutral": 30,
        }

        for cert in sustainability_certs:
            sustainability_score += cert_bonuses.get(cert, 5)

        # Carbon footprint score
        if carbon_footprint <= 0:
            sustainability_score += 30  # Carbon neutral/negative
        elif carbon_footprint <= 100:
            sustainability_score += 25
        elif carbon_footprint <= 500:
            sustainability_score += 15
        elif carbon_footprint <= 1000:
            sustainability_score += 5

        # Energy efficiency score
        sustainability_score += energy_efficiency * 0.3  # Scale 0-100 to 0-30

        # Waste reduction score
        sustainability_score += waste_reduction * 0.2  # Scale 0-100 to 0-20

        # Water management score
        sustainability_score += water_management * 0.2  # Scale 0-100 to 0-20

        # Cap the score
        sustainability_score = min(100, sustainability_score)

        details = {
            "sustainability_certifications": sustainability_certs,
            "carbon_footprint": carbon_footprint,
            "energy_efficiency_score": energy_efficiency,
            "waste_reduction_percent": waste_reduction,
            "water_management_score": water_management,
            "sustainability_rating": (
                "excellent"
                if sustainability_score >= 80
                else (
                    "good"
                    if sustainability_score >= 60
                    else "fair" if sustainability_score >= 40 else "poor"
                )
            ),
        }

        return sustainability_score, details

    def _calculate_weighted_score(self, scores: Dict[str, float]) -> float:
        """Calculate weighted overall score."""
        weighted_score = 0
        for criterion, score in scores.items():
            weight = getattr(self.evaluation_weights, criterion, 0)
            weighted_score += score * weight

        return weighted_score

    async def _assess_single_supplier_risk(
        self, supplier_data: Dict[str, Any], scores: Dict[str, float]
    ) -> RiskAssessment:
        """Assess risk for a single supplier."""
        risk_factors = {}
        overall_risk_score = 0

        for risk_type, risk_config in self.risk_factors.items():
            risk_score = await self._calculate_risk_factor(
                risk_type, supplier_data, scores
            )
            risk_factors[risk_type] = risk_score
            overall_risk_score += risk_score * risk_config["weight"]

        # Determine risk level
        if overall_risk_score >= 70:
            risk_level = "high"
        elif overall_risk_score >= 40:
            risk_level = "medium"
        else:
            risk_level = "low"

        # Identify mitigation strategies
        mitigation_strategies = await self._generate_risk_mitigation(
            risk_factors, overall_risk_score
        )

        return RiskAssessment(
            overall_risk_score=overall_risk_score,
            risk_level=risk_level,
            risk_factors=risk_factors,
            mitigation_strategies=mitigation_strategies,
            monitoring_requirements=self._determine_monitoring_requirements(risk_level),
        )

    async def _calculate_risk_factor(
        self, risk_type: str, supplier_data: Dict[str, Any], scores: Dict[str, float]
    ) -> float:
        """Calculate score for a specific risk factor."""
        if risk_type == "financial_risk":
            return await self._calculate_financial_risk(supplier_data)
        elif risk_type == "operational_risk":
            return await self._calculate_operational_risk(supplier_data)
        elif risk_type == "geopolitical_risk":
            return await self._calculate_geopolitical_risk(supplier_data)
        elif risk_type == "supply_chain_risk":
            return await self._calculate_supply_chain_risk(supplier_data)
        elif risk_type == "quality_risk":
            return await self._calculate_quality_risk(scores)
        else:
            return 50.0  # Default medium risk

    async def _calculate_financial_risk(self, supplier_data: Dict[str, Any]) -> float:
        """Calculate financial risk score."""
        financials = supplier_data.get("financials", {})
        credit_rating = financials.get("credit_rating", "BBB")
        debt_ratio = financials.get("debt_ratio", 0.5)
        profit_margin = financials.get("profit_margin", 0.1)

        risk_score = 0

        # Credit rating assessment
        rating_scores = {
            "AAA": 10,
            "AA": 20,
            "A": 30,
            "BBB": 50,
            "BB": 70,
            "B": 80,
            "CCC": 90,
            "CC": 95,
            "C": 100,
        }
        risk_score += rating_scores.get(credit_rating, 50)

        # Debt ratio assessment
        if debt_ratio >= 0.8:
            risk_score += 80
        elif debt_ratio >= 0.6:
            risk_score += 60
        elif debt_ratio >= 0.4:
            risk_score += 40
        elif debt_ratio >= 0.2:
            risk_score += 20

        # Profit margin assessment
        if profit_margin <= 0:
            risk_score += 90
        elif profit_margin <= 0.05:
            risk_score += 70
        elif profit_margin <= 0.1:
            risk_score += 50
        elif profit_margin <= 0.15:
            risk_score += 30
        else:
            risk_score += 10

        return risk_score / 3  # Average of three factors

    async def _calculate_operational_risk(self, supplier_data: Dict[str, Any]) -> float:
        """Calculate operational risk score."""
        ops_metrics = supplier_data.get("operational_metrics", {})
        capacity_utilization = ops_metrics.get("capacity_utilization", 0.7)
        equipment_age = ops_metrics.get("avg_equipment_age_years", 10)
        employee_turnover = ops_metrics.get("employee_turnover_rate", 0.1)

        risk_score = 0

        # Capacity utilization risk
        if capacity_utilization >= 0.95:
            risk_score += 90  # Very high utilization, risk of delays
        elif capacity_utilization >= 0.85:
            risk_score += 70
        elif capacity_utilization >= 0.7:
            risk_score += 50
        else:
            risk_score += 30

        # Equipment age risk
        if equipment_age >= 15:
            risk_score += 80  # Old equipment, risk of breakdowns
        elif equipment_age >= 10:
            risk_score += 60
        elif equipment_age >= 5:
            risk_score += 40
        else:
            risk_score += 20

        # Employee turnover risk
        if employee_turnover >= 0.2:
            risk_score += 85  # High turnover, risk of knowledge loss
        elif employee_turnover >= 0.1:
            risk_score += 65
        elif employee_turnover >= 0.05:
            risk_score += 45
        else:
            risk_score += 25

        return risk_score / 3

    async def _calculate_geopolitical_risk(
        self, supplier_data: Dict[str, Any]
    ) -> float:
        """Calculate geopolitical risk score."""
        location = supplier_data.get("location", {})
        country = location.get("country", "Unknown")

        # Simplified geopolitical risk assessment
        # In production, this would use external data sources
        high_risk_countries = ["Russia", "Iran", "North Korea", "Syria"]
        medium_risk_countries = ["China", "Turkey", "Brazil", "South Africa"]

        if country in high_risk_countries:
            return 85.0
        elif country in medium_risk_countries:
            return 60.0
        else:
            return 30.0

    async def _calculate_supply_chain_risk(
        self, supplier_data: Dict[str, Any]
    ) -> float:
        """Calculate supply chain risk score."""
        supply_chain = supplier_data.get("supply_chain", {})
        single_source_percent = supply_chain.get("single_source_percent", 0.3)
        lead_time_variability = supply_chain.get("lead_time_variability", 0.15)
        transportation_risk = supply_chain.get("transportation_risk_score", 50)

        risk_score = 0

        # Single source risk
        risk_score += single_source_percent * 100  # 1:1 mapping

        # Lead time variability risk
        risk_score += lead_time_variability * 100 * 0.8  # 80% weight

        # Transportation risk
        risk_score += transportation_risk * 0.6  # 60% weight

        return risk_score / 3

    async def _calculate_quality_risk(self, scores: Dict[str, float]) -> float:
        """Calculate quality risk based on quality score."""
        quality_score = scores.get("quality", 50)
        # Inverse relationship: lower quality score = higher risk
        quality_risk = 100 - quality_score
        return quality_risk

    async def _analyze_single_supplier_cost(
        self, supplier_data: Dict[str, Any], cost_score: float
    ) -> CostAnalysis:
        """Analyze cost structure for a single supplier."""
        pricing = supplier_data.get("pricing", {})
        unit_price = pricing.get("unit_price", 0)
        setup_cost = pricing.get("setup_cost", 0)
        tooling_cost = pricing.get("tooling_cost", 0)
        shipping_cost = pricing.get("shipping_cost", 0)
        payment_terms = pricing.get("payment_terms", 30)

        # Calculate total cost of ownership components
        direct_material_cost = unit_price
        direct_labor_cost = unit_price * 0.3  # Estimate
        overhead_cost = unit_price * 0.2  # Estimate
        total_unit_cost = direct_material_cost + direct_labor_cost + overhead_cost

        # Calculate cost competitiveness
        cost_competitiveness = (
            "excellent"
            if cost_score >= 85
            else "good" if cost_score >= 70 else "fair" if cost_score >= 55 else "poor"
        )

        # Identify cost optimization opportunities
        optimization_opportunities = []
        if setup_cost > 1000:
            optimization_opportunities.append("High setup cost - consider amortization")
        if tooling_cost > 5000:
            optimization_opportunities.append("High tooling cost - evaluate ROI")
        if shipping_cost > unit_price * 0.1:
            optimization_opportunities.append(
                "High shipping cost - explore alternatives"
            )
        if payment_terms < 30:
            optimization_opportunities.append(
                "Short payment terms - negotiate extension"
            )

        return CostAnalysis(
            unit_price=unit_price,
            setup_cost=setup_cost,
            tooling_cost=tooling_cost,
            shipping_cost=shipping_cost,
            total_unit_cost=total_unit_cost,
            cost_breakdown={
                "direct_material": direct_material_cost,
                "direct_labor": direct_labor_cost,
                "overhead": overhead_cost,
            },
            cost_competitiveness=cost_competitiveness,
            payment_terms_days=payment_terms,
            optimization_opportunities=optimization_opportunities,
            estimated_annual_savings=await self._estimate_cost_savings(
                unit_price, cost_score
            ),
        )

    async def _estimate_cost_savings(
        self, unit_price: float, cost_score: float
    ) -> float:
        """Estimate potential cost savings."""
        if cost_score >= 85:
            return unit_price * 0.15  # 15% potential savings
        elif cost_score >= 70:
            return unit_price * 0.10  # 10% potential savings
        elif cost_score >= 55:
            return unit_price * 0.05  # 5% potential savings
        else:
            return 0

    async def _generate_supplier_recommendations(
        self, scores: Dict[str, float], overall_score: float, component_type: str
    ) -> List[Dict[str, Any]]:
        """Generate recommendations for supplier improvement."""
        recommendations = []
        template = self.evaluation_templates.get(component_type, {})
        min_score = template.get("min_score", 70.0)

        # Check if supplier meets minimum requirements
        if overall_score < min_score:
            action_msg = f"Supplier does not meet minimum score of {min_score}"
            recommendations.append(
                {
                    "type": "requirement",
                    "priority": "high",
                    "action": action_msg,
                    "suggestion": (
                        "Consider alternative suppliers or request " "improvement plan"
                    ),
                }
            )

        # Generate recommendations for low-scoring categories
        for category, score in scores.items():
            if score < 60:  # Low score threshold
                act = f"Improve {category} performance (current: {score:.1f})"
                suggestions_text = await self._get_improvement_suggestion(
                    category, score
                )
                recommendations.append(
                    {
                        "type": "improvement",
                        "category": category,
                        "priority": "medium",
                        "action": act,
                        "suggestion": suggestions_text,
                    }
                )

        # Add specific recommendations based on component type
        if component_type == "critical_component":
            recommendations.append(
                {
                    "type": "monitoring",
                    "priority": "high",
                    "action": "Enhanced monitoring required for critical component",
                    "suggestion": (
                        "Implement real-time quality tracking and " "frequent audits"
                    ),
                }
            )

        return recommendations

    async def _get_improvement_suggestion(self, category: str, score: float) -> str:
        """Get specific improvement suggestions for a category."""
        suggestions = {
            "quality": (
                "Implement Six Sigma, enhance quality control, "
                "increase certifications"
            ),
            "cost": "Negotiate volume discounts, optimize processes, reduce waste",
            "delivery": "Improve logistics, buffer inventory, enhance planning",
            "compliance": "Obtain missing certifications, improve audit readiness",
            "innovation": "Increase R&D investment, foster innovation culture",
            "sustainability": (
                "Implement green initiatives, obtain sustainability " "certifications"
            ),
        }
        return suggestions.get(category, "Review and improve performance")

    async def _identify_compliance_gaps(
        self, certifications: List[str], component_type: str
    ) -> List[Dict[str, Any]]:
        """Identify compliance gaps for the supplier."""
        gaps = []

        for requirement in self.compliance_requirements:
            if requirement["mandatory"]:
                if requirement["certification_required"]:
                    if requirement["standard"] not in certifications:
                        gaps.append(
                            {
                                "standard": requirement["standard"],
                                "requirement": requirement["requirement"],
                                "status": "missing",
                                "criticality": (
                                    "high"
                                    if component_type == "critical_component"
                                    else "medium"
                                ),
                            }
                        )

        return gaps

    async def _generate_risk_mitigation(
        self, risk_factors: Dict[str, float], overall_risk_score: float
    ) -> List[Dict[str, Any]]:
        """Generate risk mitigation strategies."""
        mitigations = []

        for risk_type, score in risk_factors.items():
            if score >= 70:  # High risk
                mitigations.append(
                    {
                        "risk_type": risk_type,
                        "risk_score": score,
                        "mitigation_strategy": await self._get_mitigation_strategy(
                            risk_type
                        ),
                        "priority": "high",
                        "timeline": "immediate",
                    }
                )
            elif score >= 50:  # Medium risk
                mitigations.append(
                    {
                        "risk_type": risk_type,
                        "risk_score": score,
                        "mitigation_strategy": await self._get_mitigation_strategy(
                            risk_type
                        ),
                        "priority": "medium",
                        "timeline": "30 days",
                    }
                )

        if overall_risk_score >= 70:
            mitigations.append(
                {
                    "risk_type": "overall",
                    "risk_score": overall_risk_score,
                    "mitigation_strategy": (
                        "Develop comprehensive risk management plan with "
                        "regular reviews"
                    ),
                    "priority": "high",
                    "timeline": "immediate",
                }
            )

        return mitigations

    async def _get_mitigation_strategy(self, risk_type: str) -> str:
        """Get mitigation strategy for specific risk type."""
        strategies = {
            "financial_risk": (
                "Require financial guarantees, diversify suppliers, "
                "monitor financial health"
            ),
            "operational_risk": (
                "Audit operations, require contingency plans, " "dual sourcing"
            ),
            "geopolitical_risk": (
                "Diversify geographic sourcing, monitor political "
                "climate, localize inventory"
            ),
            "supply_chain_risk": (
                "Map supply chain, require transparency, " "buffer inventory"
            ),
            "quality_risk": (
                "Enhance quality requirements, increase inspections, " "implement SPC"
            ),
        }
        return strategies.get(risk_type, "Monitor and review regularly")

    def _determine_monitoring_requirements(self, risk_level: str) -> Dict[str, Any]:
        """Determine monitoring requirements based on risk level."""
        if risk_level == "high":
            return {
                "audit_frequency": "quarterly",
                "performance_review": "monthly",
                "financial_monitoring": "monthly",
                "quality_checks": "per shipment",
            }
        elif risk_level == "medium":
            return {
                "audit_frequency": "semi_annual",
                "performance_review": "quarterly",
                "financial_monitoring": "quarterly",
                "quality_checks": "random",
            }
        else:
            return {
                "audit_frequency": "annual",
                "performance_review": "semi_annual",
                "financial_monitoring": "semi_annual",
                "quality_checks": "periodic",
            }

    async def _store_evaluation_history(
        self, supplier_id: str, evaluation: SupplierEvaluation
    ):
        """Store evaluation in history."""
        if supplier_id not in self.supplier_history:
            self.supplier_history[supplier_id] = []

        self.supplier_history[supplier_id].append(
            {
                "date": datetime.now().isoformat(),
                "evaluation": (
                    evaluation.dict() if hasattr(evaluation, "dict") else evaluation
                ),
                "evaluator": self.config.name,
            }
        )

        # Keep only last 10 evaluations per supplier
        if len(self.supplier_history[supplier_id]) > 10:
            self.supplier_history[supplier_id] = self.supplier_history[supplier_id][
                -10:
            ]

    async def _perform_optimization_iterations(
        self,
        initial_evaluations: List[SupplierEvaluation],
        component_type: str,
        criteria: List[EvaluationCriteria],
    ) -> Dict[str, Any]:
        """
        Perform optimization iterations using evaluator-optimizer pattern.

        Args:
            initial_evaluations: Initial supplier evaluations
            component_type: Type of component
            criteria: Evaluation criteria

        Returns:
            Optimization results
        """
        logger.info("Starting optimization iterations")

        best_evaluations = initial_evaluations
        iteration_results = []

        for iteration in range(2, self.optimization_iterations + 2):
            logger.debug(f"Optimization iteration {iteration}")

            # Evaluate current best suppliers
            current_evaluations = await self._reevaluate_with_optimization(
                best_evaluations, component_type, criteria, iteration
            )

            # Sort by improved score
            current_evaluations.sort(key=lambda x: x.overall_score, reverse=True)

            # Calculate improvement
            if iteration > 2:
                improvement = (
                    current_evaluations[0].overall_score
                    - iteration_results[-1]["top_score"]
                )
            else:
                improvement = (
                    current_evaluations[0].overall_score
                    - initial_evaluations[0].overall_score
                )

            # Store iteration results
            iteration_results.append(
                {
                    "iteration": iteration,
                    "top_supplier": current_evaluations[0].supplier_name,
                    "top_score": current_evaluations[0].overall_score,
                    "improvement": improvement,
                    "evaluations_count": len(current_evaluations),
                }
            )

            # Check if improvement is significant
            if improvement < self.improvement_threshold * 100:
                logger.info(f"Optimization converged at iteration {iteration}")
                break

            # Update best evaluations for next iteration
            best_evaluations = current_evaluations[:3]  # Keep top 3

        # Generate final optimized recommendations
        optimized_recommendations = await self._generate_optimized_recommendations(
            best_evaluations, iteration_results
        )

        return {
            "optimization_iterations": iteration_results,
            "final_top_supplier": (
                best_evaluations[0].dict() if best_evaluations else None
            ),
            "total_improvement": (
                iteration_results[-1]["top_score"]
                - initial_evaluations[0].overall_score
                if iteration_results
                else 0
            ),
            "optimized_recommendations": optimized_recommendations,
            "convergence_reached": len(iteration_results)
            < self.optimization_iterations + 1,
        }

    async def _reevaluate_with_optimization(
        self,
        evaluations: List[SupplierEvaluation],
        component_type: str,
        criteria: List[EvaluationCriteria],
        iteration: int,
    ) -> List[SupplierEvaluation]:
        """
        Reevaluate suppliers with optimization adjustments.

        Args:
            evaluations: Current evaluations
            component_type: Component type
            criteria: Evaluation criteria
            iteration: Current iteration number

        Returns:
            Reevaluated suppliers with optimizations
        """
        optimized_evaluations = []

        for evaluation in evaluations:
            # Create enhanced supplier data with optimization suggestions
            enhanced_data = await self._enhance_supplier_data(evaluation, iteration)

            # Re-evaluate with enhanced data
            new_evaluation = await self._evaluate_single_supplier(
                enhanced_data, component_type, criteria
            )

            optimized_evaluations.append(new_evaluation)

        return optimized_evaluations

    async def _enhance_supplier_data(
        self, evaluation: SupplierEvaluation, iteration: int
    ) -> Dict[str, Any]:
        """
        Enhance supplier data with hypothetical improvements.

        Args:
            evaluation: Current evaluation
            iteration: Current iteration

        Returns:
            Enhanced supplier data
        """
        # Base supplier data from evaluation
        enhanced_data = {
            "id": evaluation.supplier_id,
            "name": evaluation.supplier_name,
            "quality_metrics": {
                "defect_rate": max(
                    0,
                    evaluation.score_details.get("quality", {}).get("defect_rate", 0.05)
                    * 0.9**iteration,
                ),
                "scrap_rate": max(
                    0,
                    evaluation.score_details.get("quality", {}).get("scrap_rate", 0.02)
                    * 0.95**iteration,
                ),
            },
            "pricing": {
                "unit_price": evaluation.score_details.get("cost", {}).get(
                    "unit_price", 100
                )
                * 0.98**iteration,
                "volume_discount": min(
                    20,
                    evaluation.score_details.get("cost", {}).get("volume_discount", 0)
                    + iteration * 2,
                ),
            },
            "delivery_metrics": {
                "on_time_rate": min(
                    0.99,
                    evaluation.score_details.get("delivery", {}).get(
                        "on_time_rate", 0.85
                    )
                    + iteration * 0.02,
                ),
                "lead_time_days": max(
                    7,
                    evaluation.score_details.get("delivery", {}).get(
                        "lead_time_days", 30
                    )
                    - iteration * 2,
                ),
            },
        }

        return enhanced_data

    async def _generate_optimized_recommendations(
        self,
        best_evaluations: List[SupplierEvaluation],
        iteration_results: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Generate optimized supplier selection recommendations."""
        if not best_evaluations:
            return {"recommendations": []}

        top_supplier = best_evaluations[0]

        recommendations = {
            "primary_recommendation": {
                "supplier": top_supplier.supplier_name,
                "score": top_supplier.overall_score,
                "confidence": min(100, top_supplier.overall_score * 0.8),
                "rationale": "Highest overall score after optimization iterations",
            },
            "secondary_options": [],
        }

        # Build secondary options list with clearer formatting
        secondary_opts = []
        for eval in best_evaluations[1:3]:
            strengths = [k for k, v in eval.category_scores.items() if v >= 80]
            if strengths:
                rationale = "Strong in %s" % ", ".join(strengths)
            else:
                rationale = "No strong categories"
            secondary_opts.append(
                {
                    "supplier": eval.supplier_name,
                    "score": eval.overall_score,
                    "strengths": strengths,
                    "rationale": rationale,
                }
            )

        recommendations["secondary_options"] = secondary_opts
        recommendations["optimization_insights"] = {
            "optimization_insights": {
                "iterations_performed": len(iteration_results),
                "total_improvement": (
                    iteration_results[-1]["top_score"]
                    - iteration_results[0]["top_score"]
                    if len(iteration_results) > 1
                    else 0
                ),
                "convergence_rate": len(iteration_results)
                / (self.optimization_iterations + 1),
            },
            "risk_mitigation_suggestions": [
                "Consider dual sourcing for critical components",
                "Establish clear performance improvement plans",
                "Implement regular review meetings",
                "Develop contingency plans for high-risk suppliers",
            ],
        }

        return recommendations

    async def _compare_suppliers(self, **kwargs) -> Dict[str, Any]:
        """Compare multiple suppliers side by side."""
        suppliers_data = kwargs.get("suppliers", [])
        component_type = kwargs.get("component_type", "standard_component")

        if len(suppliers_data) < 2:
            return {"success": False, "error": "Need at least 2 suppliers to compare"}

        # Evaluate all suppliers
        evaluations = []
        for supplier_data in suppliers_data:
            evaluation = await self._evaluate_single_supplier(
                supplier_data, component_type, list(EvaluationCriteria)
            )
            evaluations.append(evaluation)

        # Create comparison matrix
        comparison_matrix = await self._create_comparison_matrix(evaluations)

        # Generate comparison insights
        insights = await self._generate_comparison_insights(evaluations)

        return {
            "success": True,
            "data": {
                "comparison_matrix": comparison_matrix,
                "insights": insights,
                "rankings": sorted(
                    [(e.supplier_name, e.overall_score) for e in evaluations],
                    key=lambda x: x[1],
                    reverse=True,
                ),
                "best_by_category": await self._find_best_by_category(evaluations),
            },
        }

    async def _create_comparison_matrix(
        self, evaluations: List[SupplierEvaluation]
    ) -> List[Dict[str, Any]]:
        """Create comparison matrix for suppliers."""
        matrix = []

        for eval in evaluations:
            row = {
                "supplier": eval.supplier_name,
                "overall_score": eval.overall_score,
                "category_scores": eval.category_scores,
                "risk_level": eval.risk_assessment.risk_level,
                "cost_competitiveness": eval.cost_analysis.cost_competitiveness,
            }
            matrix.append(row)

        return matrix

    async def _generate_comparison_insights(
        self, evaluations: List[SupplierEvaluation]
    ) -> List[Dict[str, Any]]:
        """Generate insights from supplier comparison."""
        insights = []

        if len(evaluations) >= 2:
            # Find best in each category
            categories = list(evaluations[0].category_scores.keys())
            for category in categories:
                best_supplier = max(
                    evaluations, key=lambda x: x.category_scores.get(category, 0)
                )
                worst_supplier = min(
                    evaluations, key=lambda x: x.category_scores.get(category, 0)
                )

                insights.append(
                    {
                        "category": category,
                        "best_supplier": best_supplier.supplier_name,
                        "best_score": best_supplier.category_scores[category],
                        "worst_supplier": worst_supplier.supplier_name,
                        "worst_score": worst_supplier.category_scores[category],
                        "score_range": best_supplier.category_scores[category]
                        - worst_supplier.category_scores[category],
                    }
                )

            # Identify trade-offs
            trade_offs = []
            for i in range(len(evaluations)):
                for j in range(i + 1, len(evaluations)):
                    trade_off = await self._identify_trade_offs(
                        evaluations[i], evaluations[j]
                    )
                    if trade_off:
                        trade_offs.append(trade_off)

            insights.append({"type": "trade_offs", "data": trade_offs})

        return insights

    async def _identify_trade_offs(
        self, supplier1: SupplierEvaluation, supplier2: SupplierEvaluation
    ) -> Optional[Dict[str, Any]]:
        """Identify trade-offs between two suppliers."""
        categories = list(supplier1.category_scores.keys())
        supplier1_better = []
        supplier2_better = []

        for category in categories:
            score1 = supplier1.category_scores.get(category, 0)
            score2 = supplier2.category_scores.get(category, 0)

            if score1 > score2 + 10:  # Significant difference
                supplier1_better.append(category)
            elif score2 > score1 + 10:
                supplier2_better.append(category)

        if supplier1_better and supplier2_better:
            s1_str = ", ".join(supplier1_better)
            s2_str = ", ".join(supplier2_better)
            trade_desc = (
                f"{supplier1.supplier_name} better at {s1_str} "
                f"but {supplier2.supplier_name} better at {s2_str}"
            )
            return {
                "supplier1": supplier1.supplier_name,
                "supplier1_strengths": supplier1_better,
                "supplier2": supplier2.supplier_name,
                "supplier2_strengths": supplier2_better,
                "trade_off_description": trade_desc,
            }

        return None

    async def _find_best_by_category(
        self, evaluations: List[SupplierEvaluation]
    ) -> Dict[str, Any]:
        """Find best supplier for each category."""
        if not evaluations:
            return {}

        categories = list(evaluations[0].category_scores.keys())
        best_by_category = {}

        for category in categories:
            best_supplier = max(
                evaluations, key=lambda x: x.category_scores.get(category, 0)
            )
            best_by_category[category] = {
                "supplier": best_supplier.supplier_name,
                "score": best_supplier.category_scores[category],
            }

        return best_by_category

    async def _optimize_supplier_selection(self, **kwargs) -> Dict[str, Any]:
        """
        Optimize supplier selection for multiple components.

        Args:
            components: List of components with requirements
            budget_constraints: Budget limitations
            risk_tolerance: Acceptable risk level

        Returns:
            Optimized supplier selection
        """
        components = kwargs.get("components", [])
        budget = kwargs.get("budget_constraints", {})
        risk_tolerance = kwargs.get("risk_tolerance", "medium")

        if not components:
            return {"success": False, "error": "No components provided"}

        # Evaluate suppliers for each component
        component_evaluations = {}
        for component in components:
            component_type = component.get("type", "standard_component")
            suppliers = component.get("suppliers", [])

            if suppliers:
                evaluation_result = await self._evaluate_suppliers(
                    suppliers=suppliers, component_type=component_type, optimize=True
                )

                if evaluation_result.get("success"):
                    component_evaluations[component["id"]] = evaluation_result["data"]

        # Apply optimization constraints
        optimized_selection = await self._apply_optimization_constraints(
            component_evaluations, budget, risk_tolerance
        )

        return {
            "success": True,
            "data": {
                "component_evaluations": component_evaluations,
                "optimized_selection": optimized_selection,
                "constraints_applied": {
                    "budget": bool(budget),
                    "risk_tolerance": risk_tolerance,
                },
            },
        }

    async def _apply_optimization_constraints(
        self,
        component_evaluations: Dict[str, Any],
        budget: Dict[str, Any],
        risk_tolerance: str,
    ) -> Dict[str, Any]:
        """Apply optimization constraints to supplier selection."""
        optimized = {
            "selections": {},
            "total_cost": 0,
            "average_risk_score": 0,
            "constraints_violated": [],
        }

        for component_id, evaluations in component_evaluations.items():
            top_supplier = evaluations.get("top_supplier")
            if top_supplier:
                optimized["selections"][component_id] = top_supplier

                # Update totals
                optimized["total_cost"] += top_supplier.get("cost_analysis", {}).get(
                    "total_unit_cost", 0
                )
                optimized["average_risk_score"] += top_supplier.get(
                    "risk_assessment", {}
                ).get("overall_risk_score", 50)

        # Calculate average risk
        if optimized["selections"]:
            optimized["average_risk_score"] /= len(optimized["selections"])

        # Check budget constraint
        max_budget = budget.get("max_budget")
        if max_budget and optimized["total_cost"] > max_budget:
            optimized["constraints_violated"].append(
                {
                    "constraint": "budget",
                    "limit": max_budget,
                    "actual": optimized["total_cost"],
                    "violation": optimized["total_cost"] - max_budget,
                }
            )

        # Check risk constraint
        risk_limits = {"low": 30, "medium": 50, "high": 70}
        risk_limit = risk_limits.get(risk_tolerance, 50)
        if optimized["average_risk_score"] > risk_limit:
            optimized["constraints_violated"].append(
                {
                    "constraint": "risk",
                    "limit": risk_limit,
                    "actual": optimized["average_risk_score"],
                    "violation": optimized["average_risk_score"] - risk_limit,
                }
            )

        return optimized

    async def _assess_supplier_risk(self, **kwargs) -> Dict[str, Any]:
        """Assess risk for a single supplier or supplier group."""
        supplier_data = kwargs.get("supplier_data")
        component_type = kwargs.get("component_type", "standard_component")

        if not supplier_data:
            return {"success": False, "error": "No supplier data provided"}

        # Evaluate supplier first
        evaluation = await self._evaluate_single_supplier(
            supplier_data, component_type, list(EvaluationCriteria)
        )

        # Extract parts to keep line lengths short
        risk_assessment = (
            evaluation.risk_assessment.dict()
            if hasattr(evaluation.risk_assessment, "dict")
            else evaluation.risk_assessment
        )
        risk_factors = evaluation.risk_assessment.risk_factors
        mitigation_strategies = evaluation.risk_assessment.mitigation_strategies
        monitoring_requirements = evaluation.risk_assessment.monitoring_requirements

        return {
            "success": True,
            "data": {
                "supplier": evaluation.supplier_name,
                "risk_assessment": risk_assessment,
                "risk_factors": risk_factors,
                "mitigation_strategies": mitigation_strategies,
                "monitoring_requirements": monitoring_requirements,
            },
        }

    async def _analyze_costs(self, **kwargs) -> Dict[str, Any]:
        """Analyze costs for suppliers."""
        suppliers_data = kwargs.get("suppliers", [])
        component_type = kwargs.get("component_type", "standard_component")
        quantity = kwargs.get("quantity", 1000)

        if not suppliers_data:
            return {"success": False, "error": "No suppliers provided"}

        cost_analyses = []
        for supplier_data in suppliers_data:
            # Evaluate supplier to get cost analysis
            evaluation = await self._evaluate_single_supplier(
                supplier_data, component_type, [EvaluationCriteria.COST]
            )

            cost_analysis = evaluation.cost_analysis
            total_cost = cost_analysis.total_unit_cost * quantity
            opt_ops = cost_analysis.optimization_opportunities
            estimated_savings = cost_analysis.estimated_annual_savings * quantity / 1000

            cost_analyses.append(
                {
                    "supplier": evaluation.supplier_name,
                    "unit_cost": cost_analysis.unit_price,
                    "total_cost": total_cost,
                    "cost_breakdown": cost_analysis.cost_breakdown,
                    "optimization_opportunities": opt_ops,
                    "estimated_savings": estimated_savings,
                }
            )

        # Sort by total cost
        cost_analyses.sort(key=lambda x: x["total_cost"])

        # Calculate cost differences
        if len(cost_analyses) >= 2:
            cheapest = cost_analyses[0]["total_cost"]
            for analysis in cost_analyses[1:]:
                analysis["cost_premium"] = analysis["total_cost"] - cheapest
                analysis["premium_percentage"] = (
                    (analysis["cost_premium"] / cheapest * 100) if cheapest > 0 else 0
                )

        return {
            "success": True,
            "data": {
                "cost_analyses": cost_analyses,
                "quantity": quantity,
                "cheapest_supplier": (
                    cost_analyses[0]["supplier"] if cost_analyses else None
                ),
                "cheapest_total": (
                    cost_analyses[0]["total_cost"] if cost_analyses else 0
                ),
            },
        }

    async def _handle_custom_supplier_task(self, task: str, **kwargs) -> Dict[str, Any]:
        """Handle custom supplier analysis tasks."""
        # Use Semantic Kernel for custom tasks
        try:
            # Create a function for this specific task
            @kernel_function(
                name=task, description=f"Custom supplier analysis task: {task}"
            )
            async def custom_supplier_function(input: str) -> str:
                return f"Executed custom supplier task: {task} with input: {input}"

            # Add to kernel and execute
            self.kernel.add_function(
                plugin_name="supplier_custom_tasks", function=custom_supplier_function
            )

            result = await custom_supplier_function(kwargs.get("input", ""))

            return {"success": True, "task": task, "result": result}

        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to execute custom supplier task: {str(e)}",
            }

    async def get_supplier_history(self, supplier_id: str) -> List[Dict[str, Any]]:
        """Get evaluation history for a supplier."""
        return self.supplier_history.get(supplier_id, [])

    async def calculate_trends(self, supplier_id: str) -> Dict[str, Any]:
        """Calculate performance trends for a supplier."""
        history = await self.get_supplier_history(supplier_id)

        if len(history) < 2:
            return {"message": "Insufficient history for trend analysis"}

        # Extract scores over time
        dates = []
        scores = []
        for record in history:
            dates.append(record["date"])
            scores.append(record["evaluation"]["overall_score"])

        # Calculate trend
        if len(scores) >= 2:
            trend = (scores[-1] - scores[0]) / len(scores) if len(scores) > 0 else 0
            trend_direction = (
                "improving" if trend > 0 else "declining" if trend < 0 else "stable"
            )
        else:
            trend = 0
            trend_direction = "insufficient_data"

        return {
            "supplier_id": supplier_id,
            "total_evaluations": len(history),
            "first_evaluation": dates[0],
            "latest_evaluation": dates[-1],
            "initial_score": scores[0] if scores else 0,
            "latest_score": scores[-1] if scores else 0,
            "trend": trend,
            "trend_direction": trend_direction,
            "volatility": (max(scores) - min(scores)) if scores else 0,
        }
