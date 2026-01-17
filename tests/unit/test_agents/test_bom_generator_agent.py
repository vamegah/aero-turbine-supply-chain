"""
Unit tests for BOM Generator Agent
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.agents.bom_generator_agent import BOMGeneratorAgent
from tests.fixtures.test_data import MOCK_LLM_RESPONSES


class TestBOMGeneratorAgent:
    """Test suite for BOMGeneratorAgent"""

    @pytest.fixture
    def bom_agent(self, mock_semantic_kernel):
        """Create BOMGeneratorAgent instance."""
        agent = BOMGeneratorAgent(name="BOMGenerator", kernel=mock_semantic_kernel)

        # Mock LLM response
        mock_response = MagicMock()
        mock_response.value = MOCK_LLM_RESPONSES["bom_generation"]
        mock_semantic_kernel.invoke = AsyncMock(return_value=mock_response)

        return agent

    @pytest.mark.asyncio
    async def test_generate_bom_success(self, bom_agent):
        """Test successful BOM generation."""
        product_spec = {
            "product_name": "High-Pressure Turbine Blade",
            "model": "HP-TB-789",
            "quantity": 10,
            "material_spec": "Inconel 718",
        }

        result = await bom_agent.generate_bom(product_spec)

        # Verify method calls
        bom_agent.kernel.invoke.assert_called_once()

        # Verify result structure
        assert "components" in result
        assert "generated_at" in result
        assert "status" in result
        assert result["status"] == "success"

    @pytest.mark.asyncio
    async def test_generate_bom_with_validation(self, bom_agent):
        """Test BOM generation with input validation."""
        product_spec = {
            "product_name": "Test Product"
            # Missing required fields
        }

        result = await bom_agent.generate_bom(product_spec)

        assert result["status"] == "error"
        assert "validation" in result["errors"]

    @pytest.mark.asyncio
    async def test_extract_components_from_response(self, bom_agent):
        """Test component extraction from LLM response."""
        llm_response = MOCK_LLM_RESPONSES["bom_generation"]

        components = bom_agent._extract_components(llm_response)

        assert isinstance(components, list)
        assert len(components) > 0
        # Check component structure
        for component in components:
            assert "name" in component
            assert "quantity" in component

    @pytest.mark.asyncio
    async def test_apply_bom_templates(self, bom_agent):
        """Test BOM template application."""
        product_type = "turbine_blade"

        template = bom_agent._get_bom_template(product_type)

        assert template is not None
        assert "standard_components" in template

    @pytest.mark.asyncio
    async def test_bom_generation_performance(self, bom_agent):
        """Test BOM generation performance."""
        import time

        product_spec = {
            "product_name": "Performance Test Product",
            "model": "TEST-001",
            "quantity": 1,
        }

        start_time = time.time()
        result = await bom_agent.generate_bom(product_spec)
        end_time = time.time()

        execution_time = end_time - start_time

        # Should complete within 2 seconds for unit test
        assert execution_time < 2.0
        assert result["status"] == "success"

        @pytest.mark.parametrize(
            "standard,material,expected",
            [
                # Direct match
                ("AMS 5662", {"standards": ["AMS 5662"]}, True),
                # Prefix match (standard starts with material standard)
                ("AMS 5662", {"standards": ["AMS"]}, True),
                # Prefix match (material standard starts with standard)
                ("AMS", {"standards": ["AMS 5662"]}, True),
                # Case and dash/space insensitivity
                ("ams5662", {"standards": ["AMS 5662"]}, True),
                ("AMS-5662", {"standards": ["ams 5662"]}, True),
                # Known prefix in standard and material
                ("MIL-T-9046", {"standards": ["MIL-T-9046"]}, True),
                ("ISO 9001", {"standards": ["ISO 9001"]}, True),
                ("FAA-PART-21", {"standards": ["FAA PART 21"]}, True),
                # Known prefix in standard, generic in material
                ("AMS 1234", {"standards": ["AMS generic"]}, True),
                # No match
                ("AMS 1234", {"standards": ["MIL-T-9046"]}, False),
                ("ISO 9001", {"standards": ["AMS 5662"]}, False),
                # Empty standards
                ("AMS 5662", {"standards": []}, False),
                ("AMS 5662", {}, False),
                # Multiple standards, one matches
                ("AMS 5662", {"standards": ["MIL-T-9046", "AMS 5662"]}, True),
                ("MIL-T-9046", {"standards": ["AMS 5662", "MIL-T-9046"]}, True),
                # Known prefix in standard, present in one of the material standards
                ("NADCAP AC7110", {"standards": ["NADCAP AC7110"]}, True),
                ("EASA PART 21", {"standards": ["EASA PART 21"]}, True),
            ],
        )
        def test_check_standard_compliance(
            self, bom_agent, standard, material, expected
        ):
            result = bom_agent._check_standard_compliance(standard, material)
            assert result is expected
