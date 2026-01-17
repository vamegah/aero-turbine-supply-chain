import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from src.workflows.routing.task_router import TaskRouter, TaskType


@pytest.fixture
def mock_kernel():
    return MagicMock()


@pytest.fixture
def router(mock_kernel, request):
    p_agent = patch("src.workflows.routing.task_router.ChatCompletionAgent")
    p_orch = patch("src.workflows.routing.task_router.HandoffOrchestration")
    p_rt = patch("src.workflows.routing.task_router.InProcessRuntime")

    MockAgent = p_agent.start()
    MockOrchestration = p_orch.start()
    MockRuntime = p_rt.start()

    def _teardown():
        p_agent.stop()
        p_orch.stop()
        p_rt.stop()

    request.addfinalizer(_teardown)

    # Setup classifier agent mock
    classifier_agent = MockAgent.return_value
    classifier_agent.invoke = AsyncMock()

    # Setup specialized agents
    specialized_agents = {}
    for t in TaskType:
        agent = MockAgent.return_value
        agent.name = f"{t.value}_agent"
        specialized_agents[t.value] = agent

    # Patch TaskRouter instance
    router = TaskRouter(mock_kernel)
    router.classifier_agent = classifier_agent
    router.specialized_agents = specialized_agents
    router.runtime = MockRuntime.return_value

    # Setup orchestration mock
    orchestration = MockOrchestration.return_value
    orchestration.invoke = AsyncMock()
    result_mock = MagicMock()
    result_mock.get = AsyncMock(return_value="final_result")
    orchestration.invoke.return_value = result_mock

    return router


@pytest.mark.asyncio
async def test_route_request_success_bom(router):
    # Classifier returns BOM_REQUEST
    router.classifier_agent.invoke.return_value = MagicMock(
        content=TaskType.BOM_REQUEST.value
    )
    request = {"description": "Generate a bill of materials for engine X"}
    result = await router.route_request(request)
    assert result["task_type"] == TaskType.BOM_REQUEST.value
    assert result["routed_to"] == f"{TaskType.BOM_REQUEST.value}_agent"
    assert result["result"] == "final_result"
    assert result["routing_successful"] is True


@pytest.mark.asyncio
async def test_route_request_success_inventory(router):
    router.classifier_agent.invoke.return_value = MagicMock(
        content=TaskType.INVENTORY_CHECK.value
    )
    request = {"description": "Check inventory for part Y"}
    result = await router.route_request(request)
    assert result["task_type"] == TaskType.INVENTORY_CHECK.value
    assert result["routed_to"] == f"{TaskType.INVENTORY_CHECK.value}_agent"
    assert result["result"] == "final_result"
    assert result["routing_successful"] is True


@pytest.mark.asyncio
async def test_route_request_unknown_type_fallback(router):
    router.classifier_agent.invoke.return_value = MagicMock(content="unknown_type")
    request = {"description": "Some random request"}
    result = await router.route_request(request)
    assert result["task_type"] == "general_query"
    assert result["routed_to"] == f"{TaskType.GENERAL_QUERY.value}_agent"
    assert result["routing_successful"] is False
    assert "Unable to classify" in result["result"]


@pytest.mark.asyncio
async def test_route_request_exception(router):
    router.classifier_agent.invoke.side_effect = Exception("Classifier error")
    request = {"description": "Trigger error"}
    result = await router.route_request(request)
    assert result["task_type"] == "error"
    assert result["routed_to"] == "none"
    assert "Routing error" in result["result"]
    assert result["routing_successful"] is False


@pytest.mark.asyncio
async def test_route_request_empty_description(router):
    router.classifier_agent.invoke.return_value = MagicMock(
        content=TaskType.GENERAL_QUERY.value
    )
    request = {}
    result = await router.route_request(request)
    assert result["task_type"] == TaskType.GENERAL_QUERY.value
    assert result["routed_to"] == f"{TaskType.GENERAL_QUERY.value}_agent"
    assert result["result"] == "final_result"
    assert result["routing_successful"] is True
