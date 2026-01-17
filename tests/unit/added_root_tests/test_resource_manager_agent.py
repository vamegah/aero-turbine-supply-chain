import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime
from src.agents.resource_manager_agent import ResourceManagerAgent
from src.data_models.resource import Resource, ResourceRequirement, ResourceAllocation

# Assume these are imported from the correct modules


@pytest.fixture
def sample_resource():
    return Resource(
        id="res1",
        name="Titanium Alloy",
        type=MagicMock(value="material"),
        quantity=100,
        cost_per_unit=50.0,
        quality_grade="aerospace",
        constraints=[],
        lead_time_days=5,
        certifications=["ISO9001", "AS9100"],
    )


@pytest.fixture
def sample_requirement():
    return ResourceRequirement(
        resource_id="res1",
        quantity=10,
        duration_hours=24,
        start_time=None,
        priority="high",
        constraints=[],
    )


@pytest.fixture
def agent(sample_resource):
    agent = ResourceManagerAgent()
    agent.resource_inventory = {"res1": sample_resource}
    agent._calculate_best_fit = AsyncMock(return_value=8)
    agent._calculate_worst_fit = AsyncMock(return_value=12)
    return agent


@pytest.mark.asyncio
async def test_allocate_single_resource_first_fit(agent, sample_requirement):
    allocation = await agent._allocate_single_resource(
        sample_requirement, "proj1", "first_fit"
    )
    assert isinstance(allocation, ResourceAllocation)
    assert allocation.resource_id == "res1"
    assert allocation.quantity == sample_requirement.quantity
    assert allocation.status == "allocated"
    assert allocation.metadata["allocation_strategy"] == "first_fit"


@pytest.mark.asyncio
async def test_allocate_single_resource_best_fit(agent, sample_requirement):
    allocation = await agent._allocate_single_resource(
        sample_requirement, "proj1", "best_fit"
    )
    assert allocation.quantity == 8
    assert allocation.metadata["allocation_strategy"] == "best_fit"


@pytest.mark.asyncio
async def test_allocate_single_resource_worst_fit(agent, sample_requirement):
    allocation = await agent._allocate_single_resource(
        sample_requirement, "proj1", "worst_fit"
    )
    assert allocation.quantity == 12
    assert allocation.metadata["allocation_strategy"] == "worst_fit"


@pytest.mark.asyncio
async def test_allocate_single_resource_unknown_strategy(agent, sample_requirement):
    allocation = await agent._allocate_single_resource(
        sample_requirement, "proj1", "unknown"
    )
    assert allocation.quantity == sample_requirement.quantity
    assert allocation.metadata["allocation_strategy"] == "unknown"


@pytest.mark.asyncio
async def test_allocate_single_resource_resource_not_found(sample_requirement):
    agent = ResourceManagerAgent()
    agent.resource_inventory = {}
    with pytest.raises(ValueError) as exc:
        await agent._allocate_single_resource(sample_requirement, "proj1", "first_fit")
    assert "Resource not found" in str(exc.value)
