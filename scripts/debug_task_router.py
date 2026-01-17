import asyncio
import sys
from unittest.mock import MagicMock

# Ensure repo root is on sys.path for imports when running as a script
sys.path.insert(0, "./")
from src.workflows.routing.task_router import TaskRouter, TaskType


async def main():
    tr = TaskRouter(kernel=None)
    # Replace classifier_agent with a MagicMock to mimic test fixture
    tr.classifier_agent = MagicMock()
    tr.classifier_agent.invoke = MagicMock(
        return_value=MagicMock(content=TaskType.BOM_REQUEST.value)
    )
    req = {"description": "Generate a bill of materials for engine X"}
    try:
        res = await tr.route_request(req)
        print("RES:", res)
    except Exception as e:
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
