"""
Unit tests for Base Agent
"""

import pytest

from src.agents.base_agent import BaseAgent


class TestBaseAgent:
    """Test suite for BaseAgent"""

    @pytest.fixture
    def base_agent(self, mock_semantic_kernel):
        """Create BaseAgent instance with mocked kernel."""
        return BaseAgent(
            name="TestAgent",
            description="Test agent for unit testing",
            kernel=mock_semantic_kernel,
        )

    def test_agent_initialization(self, base_agent):
        """Test agent initialization with correct properties."""
        assert base_agent.name == "TestAgent"
        assert base_agent.description == "Test agent for unit testing"
        assert base_agent.kernel is not None
        assert base_agent.conversation_history == []

    @pytest.mark.asyncio
    async def test_execute_method(self, base_agent):
        """Test abstract execute method raises NotImplementedError."""
        with pytest.raises(NotImplementedError):
            await base_agent.execute("test input")

    def test_add_to_history(self, base_agent):
        """Test adding messages to conversation history."""
        message = {"role": "user", "content": "test message"}
        base_agent.add_to_history(message)

        assert len(base_agent.conversation_history) == 1
        assert base_agent.conversation_history[0] == message

    def test_clear_history(self, base_agent):
        """Test clearing conversation history."""
        base_agent.add_to_history({"role": "user", "content": "test"})
        base_agent.clear_history()

        assert len(base_agent.conversation_history) == 0

    @pytest.mark.asyncio
    async def test_validate_input_success(self, base_agent):
        """Test successful input validation."""
        input_data = {"required_field": "value"}
        required_fields = ["required_field"]

        result = await base_agent.validate_input(input_data, required_fields)
        assert result["is_valid"]
        assert result["errors"] == []

    @pytest.mark.asyncio
    async def test_validate_input_failure(self, base_agent):
        """Test input validation failure."""
        input_data = {"wrong_field": "value"}
        required_fields = ["required_field"]

        result = await base_agent.validate_input(input_data, required_fields)
        assert not result["is_valid"]
        assert "required_field" in result["errors"][0]
