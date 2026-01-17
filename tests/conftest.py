"""
Pytest configuration and shared fixtures
"""

import asyncio
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Add src to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))


# Async test configuration
@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def azure_config():
    """Mock Azure configuration for testing."""
    return {
        "azure_openai_endpoint": "https://mock-openai.azure.com/",
        "azure_openai_key": "mock-key",
        "azure_openai_deployment": "gpt-4",
        "azure_cosmos_endpoint": "https://mock-cosmos.documents.azure.com:443/",
        "azure_cosmos_key": "mock-cosmos-key",
    }


@pytest.fixture
def mock_semantic_kernel():
    """Mock Semantic Kernel instance."""
    mock_kernel = MagicMock()
    mock_kernel.invoke = AsyncMock()
    mock_kernel.create_function_from_prompt = MagicMock()
    return mock_kernel


@pytest.fixture
def mock_azure_openai():
    """Mock Azure OpenAI client."""
    with patch("openai.AsyncAzureOpenAI") as mock:
        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock()
        mock.return_value = mock_client
        yield mock_client
