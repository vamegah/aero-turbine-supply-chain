import pytest
from decimal import Decimal
from datetime import datetime, UTC, timedelta
from uuid import UUID

from src.data_models.supplier_model import (
    Supplier,
    SupplierScore,
    ComplianceStatus,
    CertificationType,
    RiskRating,
    SupplierEvaluation,
    SupplierScorecard,
    RiskAssessment,
    SupplierRating,
)


def test_supplier_score_overall_and_grade():
    score = SupplierScore(
        quality_score=Decimal("90"),
        delivery_score=Decimal("80"),
        cost_score=Decimal("70"),
        communication_score=Decimal("60"),
        technical_score=Decimal("50"),
    )
    overall = score.overall_score
    assert isinstance(overall, Decimal)
    assert round(overall, 2) == Decimal("75.5")
    assert score.grade == "B"


def test_supplier_update_score():
    score = SupplierScore()
    score.update_score("quality", Decimal("88"))
    assert score.quality_score == Decimal("88")
    with pytest.raises(ValueError):
        score.update_score("unknown", Decimal("50"))


def test_supplier_add_remove_certification():
    supplier = Supplier(supplier_code="S001", name="Test Supplier")
    supplier.add_certification(CertificationType.AS9100)
    assert CertificationType.AS9100 in supplier.certifications
    supplier.remove_certification(CertificationType.AS9100)
    assert CertificationType.AS9100 not in supplier.certifications


def test_supplier_performance_tier_and_delivery_reliability():
    supplier = Supplier(
        supplier_code="S002",
        name="Supplier2",
        score=SupplierScore(quality_score=Decimal("95"), delivery_score=Decimal("90")),
        total_orders=10,
        completed_orders=8,
    )
    assert supplier.performance_tier == "premier"
    assert supplier.delivery_reliability == Decimal("80.00")


def test_supplier_can_supply():
    supplier = Supplier(
        supplier_code="S003",
        name="Supplier3",
        material_specializations=["titanium"],
        certifications=[CertificationType.AS9100],
        is_active=True,
        compliance_status=ComplianceStatus.COMPLIANT,
        minimum_order_quantity=5,
    )
    assert supplier.can_supply("titanium", 10, [CertificationType.AS9100]) is True
    assert supplier.can_supply("aluminum", 10, [CertificationType.AS9100]) is False
    assert supplier.can_supply("titanium", 2, [CertificationType.AS9100]) is False
    assert supplier.can_supply("titanium", 10, [CertificationType.ISO9001]) is False


def test_supplier_to_summary_dict():
    supplier = Supplier(supplier_code="S004", name="Supplier4")
    summary = supplier.to_summary_dict()
    assert summary["id"].startswith("SUP_")
    assert summary["supplier_code"] == "S004"
    assert "score" in summary
    assert "grade" in summary


def test_supplier_evaluation_rating_and_approval():
    eval = SupplierEvaluation(
        supplier_id="S005",
        product_category="engine",
        evaluation_date=datetime.now(UTC),
        overall_score=92,
        quality_score=95,
        delivery_score=90,
        cost_score=85,
        compliance_score=90,
        innovation_score=80,
        strengths=["quality", "delivery"],
        weaknesses=["cost"],
        opportunities=[],
        threats=[],
        recommendation="approve",
        recommendation_reason="High scores",
        action_items=[],
        next_review_date=datetime.now(UTC) + timedelta(days=180),
        evaluator_name="AgentX",
        confidence_score=0.95,
    )
    assert eval.get_rating() == SupplierRating.EXCELLENT
    assert eval.is_approved() is True
    summary = eval.to_summary_dict()
    assert summary["rating"] == "excellent"
    assert summary["supplier_id"] == "S005"


def test_supplier_scorecard_fields():
    scorecard = SupplierScorecard(
        supplier_id="S006",
        period_start=datetime.now(UTC) - timedelta(days=30),
        period_end=datetime.now(UTC),
        on_time_delivery_rate=98,
        quality_acceptance_rate=97,
        invoice_accuracy=99,
        response_time_hours=2.5,
        total_orders=50,
        total_quantity=1000,
        total_value=500000,
        delivery_score=95,
        quality_score=96,
        commercial_score=94,
        overall_score=95,
        performance_assessment="Excellent",
    )
    assert scorecard.supplier_id == "S006"
    assert scorecard.delivery_score == 95
    assert scorecard.quality_score == 96
    assert scorecard.overall_score == 95


def test_risk_assessment_fields():
    assessment = RiskAssessment(
        supplier_id="S007",
        financial_risk=2,
        operational_risk=3,
        geopolitical_risk=5,
        compliance_risk=1,
    )
    assert isinstance(assessment.assessment_id, UUID)
    assert assessment.financial_risk == 2
    assert assessment.compliance_risk == 1
