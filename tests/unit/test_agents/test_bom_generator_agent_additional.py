import pytest
from unittest.mock import AsyncMock, MagicMock

from src.agents.bom_generator_agent import BOMGeneratorAgent


@pytest.mark.asyncio
async def test_generate_bom_kernel_exception_returns_fallback():
    mock_kernel = MagicMock()

    async def raise_exc(_):
        raise RuntimeError("LLM failure")

    mock_kernel.invoke = AsyncMock(side_effect=raise_exc)

    agent = BOMGeneratorAgent(kernel=mock_kernel)

    product_spec = {"product_name": "X", "model": "M", "quantity": 1}
    res = await agent.generate_bom(product_spec)

    assert res["status"] == "success"
    assert "components" in res
    assert "errors" in res and "exception" in res["errors"]


def test_check_standard_compliance():
    agent = BOMGeneratorAgent()

    material = {"standards": ["AMS 5662", "MIL-N-25471"]}
    assert agent._check_standard_compliance("AMS 5662", material)
    assert agent._check_standard_compliance("AMS", material)
    assert agent._check_standard_compliance("MIL", material)

    material2 = {"standards": ["Generic-STD"]}
    assert not agent._check_standard_compliance("AMS 5662", material2)

    material3 = {"standards": ["AMS generic"]}
    assert agent._check_standard_compliance("AMS 123", material3)
