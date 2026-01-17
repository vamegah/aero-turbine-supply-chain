import pytest
import asyncio
from src.agents.supplier_analyzer_agent import SupplierAnalyzerAgent


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "supplier_data,component_type,expected_score,expected_competitiveness",
    [
        # Excellent price, good discount, best incoterms
        (
            {
                "pricing": {
                    "unit_price": 90,
                    "market_price": 100,
                    "volume_discount": 5,
                    "payment_terms": 30,
                    "incoterms": "DDP",
                }
            },
            "critical_aerospace",
            100.0,  # capped at 100
            "competitive",
        ),
        # Slightly above market, moderate discount, FOB incoterms
        (
            {
                "pricing": {
                    "unit_price": 105,
                    "market_price": 100,
                    "volume_discount": 2,
                    "payment_terms": 45,
                    "incoterms": "FOB",
                }
            },
            "standard_component",
            74.0,  # 65 + 4 + 5 = 74
            "average",
        ),
        # Significantly above market, no discount, EXW incoterms
        (
            {
                "pricing": {
                    "unit_price": 130,
                    "market_price": 100,
                    "volume_discount": 0,
                    "payment_terms": 90,
                    "incoterms": "EXW",
                }
            },
            "commodity",
            30.0,  # no bonuses
            "very_high",
        ),
        # No market price, should default to 50
        (
            {
                "pricing": {
                    "unit_price": 0,
                    "market_price": 0,
                    "volume_discount": 0,
                    "payment_terms": 30,
                    "incoterms": "CIF",
                }
            },
            "critical_aerospace",
            63.0,  # 50 + 5 + 8
            None,
        ),
        # Excellent price ratio, high discount, FCA incoterms
        (
            {
                "pricing": {
                    "unit_price": 80,
                    "market_price": 100,
                    "volume_discount": 10,
                    "payment_terms": 25,
                    "incoterms": "FCA",
                }
            },
            "structural",
            100.0,  # 95 + 20 + 5 + 2 = 122, capped at 100
            "excellent",
        ),
    ],
)
async def test_evaluate_cost(
    supplier_data, component_type, expected_score, expected_competitiveness
):
    agent = SupplierAnalyzerAgent()
    score, details = await agent._evaluate_cost(supplier_data, component_type)
    assert pytest.approx(score, abs=0.1) == expected_score
    if expected_competitiveness is not None:
        assert details["cost_competitiveness"] == expected_competitiveness
    else:
        assert details["cost_competitiveness"] is not None
    assert "unit_price" in details
    assert "market_price" in details
    assert "price_ratio" in details
    assert "volume_discount" in details
    assert "payment_terms" in details
    assert "incoterms" in details
    assert "price_variance" in details
