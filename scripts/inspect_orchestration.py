import asyncio, sys

sys.path.insert(0, "./")
from unittest.mock import AsyncMock, MagicMock, patch
from src.workflows.routing.task_router import TaskRouter, TaskType


async def main():
    mock_kernel = MagicMock()
    with (
        patch("src.workflows.routing.task_router.ChatCompletionAgent") as MockAgent,
        patch(
            "src.workflows.routing.task_router.HandoffOrchestration"
        ) as MockOrchestration,
        patch("src.workflows.routing.task_router.InProcessRuntime") as MockRuntime,
    ):
        classifier_agent = MockAgent.return_value
        classifier_agent.invoke = AsyncMock()

        specialized_agents = {}
        for t in TaskType:
            agent = MockAgent.return_value
            agent.name = f"{t.value}_agent"
            specialized_agents[t.value] = agent

        router = TaskRouter(mock_kernel)
        router.classifier_agent = classifier_agent
        router.specialized_agents = specialized_agents
        router.runtime = MockRuntime.return_value

        orchestration = MockOrchestration.return_value
        orchestration.invoke = AsyncMock()
        result_mock = MagicMock()
        result_mock.get = AsyncMock(return_value="final_result")
        orchestration.invoke.return_value = result_mock

        # Set classifier to return MagicMock with content
        router.classifier_agent.invoke.return_value = MagicMock(
            content=TaskType.BOM_REQUEST.value
        )

        # Run route_request and inspect
        res = await router.route_request(
            {"description": "Generate a bill of materials"}
        )
        print("RES:", res)
        print("orchestration:", orchestration)
        print("orchestration.invoke.return_value:", orchestration.invoke.return_value)
        print(
            "type orchestration.invoke.return_value:",
            type(orchestration.invoke.return_value),
        )


if __name__ == "__main__":
    asyncio.run(main())
