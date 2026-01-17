import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from src.agents.po_creator_agent import POCreatorAgent


@pytest.fixture
def agent():
    # Minimal config, kernel, and mocks for dependencies
    agent = POCreatorAgent(
        config=MagicMock(),
        kernel=MagicMock(),
        po_database=None,
        approval_workflow=None,
    )
    # Patch internal methods to avoid full workflow execution
    agent._execute_stage = AsyncMock(return_value={"success": True})
    agent._update_context = AsyncMock()
    agent._generate_po_from_context = AsyncMock(
        return_value=MagicMock(
            dict=MagicMock(
                return_value={
                    "po_number": "PO123",
                    "status": "approved",
                    "total_amount": 1000,
                }
            ),
            po_number="PO123",
            status="approved",
            total_amount=1000,
        )
    )
    agent.po_database = None
    return agent


@pytest.mark.asyncio
async def test_create_purchase_order_success(agent):
    requirements = {
        "items": [{"id": "item1", "quantity": 2}],
        "delivery_date": "2024-07-01",
        "budget_approval": True,
    }
    result = await agent._create_purchase_order(
        requirements=requirements, po_type="standard", auto_approve=True
    )
    assert result["success"] is True
    assert result["data"]["po_number"] == "PO123"
    assert result["data"]["status"] == "approved"
    assert result["data"]["total_amount"] == 1000
    assert result["metadata"]["po_type"] == "standard"
    assert result["metadata"]["auto_approved"] is True


@pytest.mark.asyncio
async def test_create_purchase_order_missing_requirements(agent):
    result = await agent._create_purchase_order(requirements=None)
    assert result["success"] is False
    assert "No requirements provided" in result["error"]


@pytest.mark.asyncio
async def test_create_purchase_order_stage_failure(agent):
    # Simulate a stage failure
    agent._execute_stage = AsyncMock(
        side_effect=[
            {"success": True},
            {"success": False, "error": "Supplier selection failed"},
        ]
    )
    requirements = {
        "items": [{"id": "item1", "quantity": 2}],
        "delivery_date": "2024-07-01",
        "budget_approval": True,
    }
    # Only two stages will be executed before failure
    agent.creation_stages = [MagicMock(value="stage1"), MagicMock(value="stage2")]
    result = await agent._create_purchase_order(requirements=requirements)
    assert result["success"] is False
    assert "Stage stage2 failed" in result["error"]
    assert "stage2" in result["completed_stages"]


@pytest.mark.asyncio
async def test_create_purchase_order_exception_in_stage(agent):
    # Simulate exception in stage
    def raise_exception(*args, **kwargs):
        raise Exception("Unexpected error")

    agent._execute_stage = AsyncMock(side_effect=[{"success": True}, raise_exception])
    requirements = {
        "items": [{"id": "item1", "quantity": 2}],
        "delivery_date": "2024-07-01",
        "budget_approval": True,
    }
    agent.creation_stages = [MagicMock(value="stage1"), MagicMock(value="stage2")]
    result = await agent._create_purchase_order(requirements=requirements)
    assert result["success"] is False
    assert "exception" in result["error"]


@pytest.mark.asyncio
async def test_create_purchase_order_po_database_storage():
    agent = POCreatorAgent(
        config=MagicMock(),
        kernel=MagicMock(),
        po_database=AsyncMock(),
        approval_workflow=None,
    )
    agent._execute_stage = AsyncMock(return_value={"success": True})
    agent._update_context = AsyncMock()
    po_mock = MagicMock(
        dict=MagicMock(
            return_value={
                "po_number": "PO999",
                "status": "approved",
                "total_amount": 500,
            }
        ),
        po_number="PO999",
        status="approved",
        total_amount=500,
    )
    agent._generate_po_from_context = AsyncMock(return_value=po_mock)
    agent._store_purchase_order = AsyncMock()
    requirements = {
        "items": [{"id": "item2", "quantity": 1}],
        "delivery_date": "2024-08-01",
        "budget_approval": True,
    }
    result = await agent._create_purchase_order(requirements=requirements)
    agent._store_purchase_order.assert_awaited_once_with(po_mock)
    assert result["success"] is True
    assert result["data"]["po_number"] == "PO999"


import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from src.agents.po_creator_agent import POCreatorAgent


@pytest.fixture
def agent():
    # Minimal config, kernel, and mocks for dependencies
    agent = POCreatorAgent(
        config=MagicMock(),
        kernel=MagicMock(),
        po_database=None,
        approval_workflow=None,
    )
    # Patch internal methods to avoid full workflow execution
    agent._execute_stage = AsyncMock(return_value={"success": True})
    agent._update_context = AsyncMock()
    agent._generate_po_from_context = AsyncMock(
        return_value=MagicMock(
            dict=MagicMock(
                return_value={
                    "po_number": "PO123",
                    "status": "approved",
                    "total_amount": 1000,
                }
            ),
            po_number="PO123",
            status="approved",
            total_amount=1000,
        )
    )
    agent.po_database = None
    return agent


@pytest.mark.asyncio
async def test_create_purchase_order_success(agent):
    requirements = {
        "items": [{"id": "item1", "quantity": 2}],
        "delivery_date": "2024-07-01",
        "budget_approval": True,
    }
    result = await agent._create_purchase_order(
        requirements=requirements, po_type="standard", auto_approve=True
    )
    assert result["success"] is True
    assert result["data"]["po_number"] == "PO123"
    assert result["data"]["status"] == "approved"
    assert result["data"]["total_amount"] == 1000
    assert result["metadata"]["po_type"] == "standard"
    assert result["metadata"]["auto_approved"] is True


@pytest.mark.asyncio
async def test_create_purchase_order_missing_requirements(agent):
    result = await agent._create_purchase_order(requirements=None)
    assert result["success"] is False
    assert "No requirements provided" in result["error"]


@pytest.mark.asyncio
async def test_create_purchase_order_stage_failure(agent):
    # Simulate a stage failure
    agent._execute_stage = AsyncMock(
        side_effect=[
            {"success": True},
            {"success": False, "error": "Supplier selection failed"},
        ]
    )
    requirements = {
        "items": [{"id": "item1", "quantity": 2}],
        "delivery_date": "2024-07-01",
        "budget_approval": True,
    }
    # Only two stages will be executed before failure
    agent.creation_stages = [MagicMock(value="stage1"), MagicMock(value="stage2")]
    result = await agent._create_purchase_order(requirements=requirements)
    assert result["success"] is False
    assert "Stage stage2 failed" in result["error"]
    assert "stage2" in result["completed_stages"]


@pytest.mark.asyncio
async def test_create_purchase_order_exception_in_stage(agent):
    # Simulate exception in stage
    def raise_exception(*args, **kwargs):
        raise Exception("Unexpected error")

    agent._execute_stage = AsyncMock(side_effect=[{"success": True}, raise_exception])
    requirements = {
        "items": [{"id": "item1", "quantity": 2}],
        "delivery_date": "2024-07-01",
        "budget_approval": True,
    }
    agent.creation_stages = [MagicMock(value="stage1"), MagicMock(value="stage2")]
    result = await agent._create_purchase_order(requirements=requirements)
    assert result["success"] is False
    assert "exception" in result["error"]


@pytest.mark.asyncio
async def test_create_purchase_order_po_database_storage():
    agent = POCreatorAgent(
        config=MagicMock(),
        kernel=MagicMock(),
        po_database=AsyncMock(),
        approval_workflow=None,
    )
    agent._execute_stage = AsyncMock(return_value={"success": True})
    agent._update_context = AsyncMock()
    po_mock = MagicMock(
        dict=MagicMock(
            return_value={
                "po_number": "PO999",
                "status": "approved",
                "total_amount": 500,
            }
        ),
        po_number="PO999",
        status="approved",
        total_amount=500,
    )
    agent._generate_po_from_context = AsyncMock(return_value=po_mock)
    agent._store_purchase_order = AsyncMock()
    requirements = {
        "items": [{"id": "item2", "quantity": 1}],
        "delivery_date": "2024-08-01",
        "budget_approval": True,
    }
    result = await agent._create_purchase_order(requirements=requirements)
    agent._store_purchase_order.assert_awaited_once_with(po_mock)
    assert result["success"] is True
    assert result["data"]["po_number"] == "PO999"
