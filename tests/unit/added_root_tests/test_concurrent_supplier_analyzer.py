import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.workflows.parallelization.concurrent_supplier_analyzer import (
    ConcurrentSupplierAnalyzer,
)


@pytest.fixture
def mock_kernel():
    return MagicMock()


@pytest.fixture
def analyzer(mock_kernel):
    # Patch ChatCompletionAgent and InProcessRuntime to avoid real imports
    with (
        patch(
            "src.workflows.parallelization.concurrent_supplier_analyzer.ChatCompletionAgent"
        ) as MockAgent,
        patch(
            "src.workflows.parallelization.concurrent_supplier_analyzer.InProcessRuntime"
        ) as MockRuntime,
    ):
        MockAgent.return_value = MagicMock(name="MockAgent")
        MockRuntime.return_value = MagicMock()
        yield ConcurrentSupplierAnalyzer(mock_kernel)


def test_initialization_creates_agents(analyzer):
    agents = analyzer.get_specialized_agents()
    assert len(agents) == 4
    for agent in agents:
        assert agent is not None


@pytest.mark.asyncio
async def test_analyze_multiple_success(analyzer):
    supplier_ids = ["SUP1", "SUP2"]

    # Patch orchestration and runtime
    with patch(
        "src.workflows.parallelization.concurrent_supplier_analyzer.ConcurrentOrchestration"
    ) as MockOrch:
        mock_orch = MagicMock()
        MockOrch.return_value = mock_orch

        # Mock result.get() to return a fake analysis string
        fake_result = AsyncMock()
        fake_result.get.return_value = "Quality score: 90\nDelivery score: 80\nCost score: 70\nCompliance score: 60"
        mock_orch.invoke.return_value = fake_result

        analyzer.runtime.start = AsyncMock()

        result = await analyzer.analyze_multiple(supplier_ids)

        assert result["status"] == "success"
        assert set(result["supplier_analyses"].keys()) == set(supplier_ids)
        for analysis in result["supplier_analyses"].values():
            assert "scores" in analysis
            assert all(
                metric in analysis["scores"]
                for metric in ["quality", "delivery", "cost", "compliance"]
            )
        assert "recommendations" in result
        assert "agents_used" in result
        assert len(result["agents_used"]) == 4


@pytest.mark.asyncio
async def test_analyze_multiple_handles_exception(analyzer):
    supplier_ids = ["SUP1"]

    with patch(
        "src.workflows.parallelization.concurrent_supplier_analyzer.ConcurrentOrchestration",
        side_effect=Exception("fail"),
    ):
        analyzer.runtime.start = AsyncMock()
        result = await analyzer.analyze_multiple(supplier_ids)
        assert result["status"] == "error"
        assert "error" in result
        assert result["supplier_analyses"] == {}


def test_parse_analysis_extracts_scores(analyzer):
    analysis_output = (
        "Quality score: 85\nDelivery score: 75\nCost score: 65\nCompliance score: 95"
    )
    parsed = analyzer._parse_analysis(analysis_output)
    assert parsed["scores"]["quality"] == 85
    assert parsed["scores"]["delivery"] == 75
    assert parsed["scores"]["cost"] == 65
    assert parsed["scores"]["compliance"] == 95
    assert "summary" in parsed


def test_extract_score_returns_default(analyzer):
    text = "No score here"
    score = analyzer._extract_score(text, "quality")
    assert score == 50


@pytest.mark.asyncio
async def test_generate_recommendations(analyzer):
    analyses = {
        "SUP1": {
            "scores": {"quality": 80, "delivery": 70, "cost": 60, "compliance": 90}
        },
        "SUP2": {
            "scores": {"quality": 60, "delivery": 60, "cost": 60, "compliance": 60}
        },
    }
    recs = await analyzer._generate_recommendations(analyses)
    assert recs["recommended_supplier"] == "SUP1"
    assert "recommendation_reason" in recs
    assert recs["supplier_rankings"][0][0] == "SUP1"


@pytest.mark.asyncio
async def test_analyze_single_delegates_to_multiple(analyzer):
    with patch.object(
        analyzer, "analyze_multiple", AsyncMock(return_value={"status": "success"})
    ) as mock_analyze_multiple:
        result = await analyzer.analyze_single("SUP1")
        mock_analyze_multiple.assert_awaited_once_with(["SUP1"])
        assert result["status"] == "success"
