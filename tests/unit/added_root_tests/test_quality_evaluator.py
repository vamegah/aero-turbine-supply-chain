import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from src.workflows.evaluator_optimizer.quality_evaluator import QualityEvaluator


@pytest.fixture
def mock_kernel():
    return MagicMock()


@pytest.fixture
def mock_chat_agent():
    agent = MagicMock()
    agent.invoke = AsyncMock(
        return_value=MagicMock(
            content="COMPLETENESS: 8/10\nACCURACY: 9/10\nCONSISTENCY: 7/10\nCOMPLIANCE: 8/10\nACTIONABILITY: 7/10\nAll good.\n"
        )
    )
    return agent


@pytest.fixture
def mock_validation_agent():
    agent = MagicMock()
    agent.invoke = AsyncMock(return_value=MagicMock(content="No issues found."))
    return agent


@pytest.fixture
def evaluator(mock_kernel, mock_chat_agent, mock_validation_agent):
    with patch(
        "src.workflows.evaluator_optimizer.quality_evaluator.ChatCompletionAgent"
    ) as MockAgent:
        MockAgent.side_effect = [mock_chat_agent, mock_validation_agent]
        return QualityEvaluator(mock_kernel)


@pytest.mark.asyncio
async def test_evaluate_success(evaluator):
    workflow_output = {
        "bom": {"part": "A", "qty": 10},
        "inventory": {"A": 5},
        "suppliers": [{"name": "SupplierX"}],
        "purchase_orders": [{"po": 123}],
        "metadata": {"run_id": "abc"},
    }
    result = await evaluator.evaluate(workflow_output)
    assert result["status"] == "success"
    assert "evaluation" in result
    assert isinstance(result["evaluation"]["overall_score"], float)
    assert result["evaluation"]["overall_score"] > 0
    assert "raw_evaluation" in result
    assert "raw_validation" in result


def test_prepare_evaluation_context(evaluator):
    output = {
        "bom": {"part": "A", "qty": 10},
        "inventory": {"A": 5},
        "suppliers": [{"name": "SupplierX"}],
        "purchase_orders": [{"po": 123}],
        "metadata": {"run_id": "abc"},
    }
    context = evaluator._prepare_evaluation_context(output)
    assert "BILL OF MATERIALS:" in context
    assert "INVENTORY ANALYSIS:" in context
    assert "SUPPLIER ANALYSIS:" in context
    assert "PURCHASE ORDERS:" in context
    assert "WORKFLOW METADATA:" in context


def test_parse_evaluation_basic(evaluator):
    eval_text = (
        "COMPLETENESS: 8/10\n"
        "ACCURACY: 9/10\n"
        "CONSISTENCY: 7/10\n"
        "COMPLIANCE: 8/10\n"
        "ACTIONABILITY: 7/10\n"
        "All good.\n"
    )
    val_text = "No issues found."
    result = evaluator._parse_evaluation(eval_text, val_text)
    assert result["overall_score"] == 7.8
    assert result["criterion_scores"]["completeness"] == 8.0
    assert result["criterion_scores"]["accuracy"] == 9.0
    assert isinstance(result["feedback_sections"], list)
    assert result["validation_issues"] == []


@pytest.mark.asyncio
async def test_evaluate_batch(evaluator):
    outputs = [
        {
            "bom": {"part": "A"},
            "inventory": {},
            "suppliers": [],
            "purchase_orders": [],
            "metadata": {},
        },
        {
            "bom": {"part": "B"},
            "inventory": {},
            "suppliers": [],
            "purchase_orders": [],
            "metadata": {},
        },
    ]
    results = await evaluator.evaluate_batch(outputs)
    assert len(results) == 2
    for res in results:
        assert res["status"] == "success"
        assert "comparative_analysis" in res
        assert "average_score" in res["comparative_analysis"]


def test_generate_comparative_analysis(evaluator):
    evals = [
        {
            "status": "success",
            "evaluation": {"overall_score": 8.0, "validation_issues": ["issue1"]},
        },
        {
            "status": "success",
            "evaluation": {
                "overall_score": 7.0,
                "validation_issues": ["issue1", "issue2"],
            },
        },
    ]
    result = evaluator._generate_comparative_analysis(evals)
    assert result["number_of_outputs"] == 2
    assert result["average_score"] == 7.5
    assert "common_issues" in result
    assert result["recommendation"].startswith("Focus on improving")
