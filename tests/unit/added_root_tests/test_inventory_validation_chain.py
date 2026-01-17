import pytest
from unittest import mock
from src.workflows.prompt_chains import inventory_validation_chain
import importlib


@pytest.mark.asyncio
async def test_execute_chain_invokes_agents(monkeypatch):
    # Mock kernel and agents
    mock_kernel = mock.Mock()
    mock_runtime = mock.AsyncMock()
    mock_checker_agent = mock.Mock()
    mock_optimizer_agent = mock.Mock()
    mock_orchestration = mock.AsyncMock()
    mock_result = mock.AsyncMock()
    mock_result.get = mock.AsyncMock(return_value={"status": "ok"})

    # Patch agent and orchestration classes
    monkeypatch.setattr(
        inventory_validation_chain,
        "InProcessRuntime",
        mock.Mock(return_value=mock_runtime),
    )
    monkeypatch.setattr(
        inventory_validation_chain,
        "ChatCompletionAgent",
        lambda kernel, name, instructions: mock.Mock(),
    )
    monkeypatch.setattr(
        inventory_validation_chain,
        "SequentialOrchestration",
        lambda members: mock_orchestration,
    )
    mock_orchestration.invoke = mock.AsyncMock(return_value=mock_result)

    chain = inventory_validation_chain.InventoryValidationChain(mock_kernel)
    components = ["comp1", "comp2"]
    result = await chain.execute(components)

    assert "inventory_status" in result
    assert result["chain_type"] == "validation_optimization"
    mock_runtime.start.assert_awaited()
    mock_orchestration.invoke.assert_awaited()


def test_import_error_on_missing_semantic_kernel(monkeypatch):
    # Simulate ImportError for Semantic Kernel agents
    monkeypatch.setitem(
        inventory_validation_chain.__dict__, "__builtins__", __builtins__
    )
    monkeypatch.setattr(
        inventory_validation_chain, "ChatCompletionAgent", None, raising=False
    )
    monkeypatch.setattr(
        inventory_validation_chain, "SequentialOrchestration", None, raising=False
    )
    monkeypatch.setattr(
        inventory_validation_chain, "InProcessRuntime", None, raising=False
    )

    with mock.patch.dict(
        "sys.modules",
        {"semantic_kernel.agents": None, "semantic_kernel.agents.runtime": None},
    ):
        with pytest.raises(ImportError) as excinfo:
            importlib.reload(inventory_validation_chain)
        assert "Please upgrade Semantic Kernel" in str(excinfo.value)
