import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from src.agents.validator_agent import ValidatorAgent


@pytest.mark.asyncio
async def test_validate_agent_output_success(monkeypatch):
    agent = ValidatorAgent(config=MagicMock(name="Validator"), kernel=None)

    # Mock dependencies
    monkeypatch.setattr(
        agent,
        "_perform_comprehensive_validation",
        AsyncMock(
            return_value=[
                {"passed": True, "severity": "high"},
                {"passed": True, "severity": "medium"},
            ]
        ),
    )
    monkeypatch.setattr(agent, "_calculate_quality_score", AsyncMock(return_value=95.0))
    monkeypatch.setattr(
        agent, "_determine_overall_status", MagicMock(return_value="valid")
    )
    monkeypatch.setattr(
        agent,
        "_generate_validation_recommendations",
        AsyncMock(return_value=["All good"]),
    )
    monkeypatch.setattr(agent, "_store_validation_history", AsyncMock())

    output_data = {"id": "123", "status": "active", "timestamp": "2024-06-01T12:00:00Z"}
    result = await agent._validate_agent_output(
        agent_type="BOMGeneratorAgent",
        agent_name="bom_agent_1",
        output_data=output_data,
        validation_type="comprehensive",
    )

    assert result["success"] is True
    assert result["valid"] is True
    assert result["quality_score"] == 95.0
    assert result["has_errors"] is False
    assert "data" in result


@pytest.mark.asyncio
async def test_validate_agent_output_no_output_data():
    agent = ValidatorAgent(config=MagicMock(name="Validator"), kernel=None)
    result = await agent._validate_agent_output(
        agent_type="BOMGeneratorAgent",
        agent_name="bom_agent_1",
        output_data=None,
        validation_type="comprehensive",
    )
    assert result["success"] is False
    assert result["error"] == "No output data provided"


@pytest.mark.asyncio
async def test_validate_agent_output_with_errors(monkeypatch):
    agent = ValidatorAgent(config=MagicMock(name="Validator"), kernel=None)

    monkeypatch.setattr(
        agent,
        "_perform_comprehensive_validation",
        AsyncMock(
            return_value=[
                {"passed": False, "severity": "high"},
                {"passed": True, "severity": "medium"},
            ]
        ),
    )
    monkeypatch.setattr(agent, "_calculate_quality_score", AsyncMock(return_value=60.0))
    monkeypatch.setattr(
        agent, "_determine_overall_status", MagicMock(return_value="invalid")
    )
    monkeypatch.setattr(
        agent,
        "_generate_validation_recommendations",
        AsyncMock(return_value=["Fix required fields"]),
    )
    monkeypatch.setattr(agent, "_store_validation_history", AsyncMock())

    output_data = {"id": "123"}
    result = await agent._validate_agent_output(
        agent_type="BOMGeneratorAgent",
        agent_name="bom_agent_1",
        output_data=output_data,
        validation_type="comprehensive",
    )

    assert result["success"] is True
    assert result["valid"] is False
    assert result["quality_score"] == 60.0
    assert result["has_errors"] is True


@pytest.mark.asyncio
async def test_validate_agent_output_custom_validation(monkeypatch):
    agent = ValidatorAgent(config=MagicMock(name="Validator"), kernel=None)

    monkeypatch.setattr(
        agent,
        "_perform_custom_validation",
        AsyncMock(
            return_value=[
                {"passed": True, "severity": "medium"},
            ]
        ),
    )
    monkeypatch.setattr(agent, "_calculate_quality_score", AsyncMock(return_value=88.0))
    monkeypatch.setattr(
        agent, "_determine_overall_status", MagicMock(return_value="valid")
    )
    monkeypatch.setattr(
        agent,
        "_generate_validation_recommendations",
        AsyncMock(return_value=["Custom validation passed"]),
    )
    monkeypatch.setattr(agent, "_store_validation_history", AsyncMock())

    output_data = {"id": "456", "status": "done"}
    result = await agent._validate_agent_output(
        agent_type="POCreatorAgent",
        agent_name="po_agent_1",
        output_data=output_data,
        validation_type="data_integrity",
    )

    assert result["success"] is True
    assert result["valid"] is True
    assert result["quality_score"] == 88.0
    assert result["has_errors"] is False
