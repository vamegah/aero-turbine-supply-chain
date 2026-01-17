"""
Unit tests for Prompt Chain workflows
"""

from unittest.mock import AsyncMock

import pytest

from src.workflows.prompt_chains.bom_generation_chain import BOMGenerationChain


class TestPromptChains:
    """Test suite for prompt chain workflows"""

    @pytest.fixture
    def bom_chain(self):
        """Create BOM generation chain."""
        chain = BOMGenerationChain()
        chain.initialize_with_mocks()
        return chain

    @pytest.mark.asyncio
    async def test_chain_execution(self, bom_chain):
        """Test sequential chain execution."""
        product_spec = {"name": "Test Product"}

        result = await bom_chain.execute(product_spec)

        # Verify chain executed all steps
        assert len(result["chain_steps"]) == 3  # Specification, Generation, Validation
        assert result["status"] == "success"

    @pytest.mark.asyncio
    async def test_chain_with_intermediate_validation(self, bom_chain):
        """Test chain with intermediate validation steps."""
        # Mock validation failure
        bom_chain.validation_step.execute = AsyncMock(
            return_value={"is_valid": False, "errors": ["Invalid component"]}
        )

        result = await bom_chain.execute({})

        assert result["status"] == "failed"
        assert "errors" in result
