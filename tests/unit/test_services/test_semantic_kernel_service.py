"""
Unit tests for Semantic Kernel Service
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from semantic_kernel import Kernel

from src.services.semantic_kernel_service import SemanticKernelService
from src.services.semantic_kernel_service import MemoryStore
from src.services.semantic_kernel_service import MemoryStore
from src.services.semantic_kernel_service import MemoryStore
from src.services.semantic_kernel_service import PluginManager


class TestSemanticKernelService:
    """Test suite for SemanticKernelService"""

    @pytest.fixture
    def sk_service(self, azure_config):
        """Create SemanticKernelService instance."""
        return SemanticKernelService(azure_config)

    def test_service_initialization(self, sk_service):
        """Test service initialization."""
        assert sk_service.azure_config is not None
        assert sk_service.kernels == {}

    @patch("semantic_kernel.Kernel")
    def test_create_kernel_success(self, mock_kernel_class, sk_service):
        """Test successful kernel creation."""
        mock_kernel = MagicMock(spec=Kernel)
        mock_kernel_class.return_value = mock_kernel

        kernel = sk_service.create_kernel("test_kernel")

        assert kernel is not None
        assert "test_kernel" in sk_service.kernels

    def test_register_plugin(self, sk_service):
        """Test plugin registration."""
        mock_kernel = MagicMock()
        mock_plugin = MagicMock()

        sk_service.register_plugin(mock_kernel, "test_plugin", mock_plugin)

        mock_kernel.add_plugin.assert_called_once_with(
            mock_plugin, plugin_name="test_plugin"
        )

    @pytest.mark.asyncio
    async def test_execute_prompt_success(self, sk_service):
        """Test successful prompt execution."""
        mock_kernel = MagicMock()
        mock_function = MagicMock()
        mock_result = MagicMock()
        mock_result.value = "Test response"

        mock_kernel.invoke = AsyncMock(return_value=mock_result)
        mock_kernel.create_function_from_prompt.return_value = mock_function

        response = await sk_service.execute_prompt(
            kernel=mock_kernel, prompt_template="Test prompt", context={"input": "test"}
        )

        assert response == "Test response"
        mock_kernel.invoke.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_prompt_with_variables(self, sk_service):
        """Test prompt execution with variables."""
        mock_kernel = MagicMock()
        mock_result = MagicMock()
        mock_result.value = "Response with variables"
        mock_kernel.invoke = AsyncMock(return_value=mock_result)

        context = {"product_name": "Turbine Blade", "quantity": 10, "priority": "high"}

        response = await sk_service.execute_prompt(
            kernel=mock_kernel,
            prompt_template="Generate BOM for {{$product_name}}",
            context=context,
        )

        assert response == "Response with variables"

    def test_create_prompt_template(self, sk_service):
        """Test prompt template creation."""
        template_config = {
            "name": "bom_generation",
            "template": "Generate BOM for {{$product}}",
            "description": "BOM generation template",
            "max_tokens": 1000,
        }

        prompt_function = sk_service.create_prompt_template(template_config)

        assert prompt_function is not None
        assert prompt_function.name == "bom_generation"

    @patch("semantic_kernel.connectors.ai.open_ai.AzureChatCompletion")
    def test_configure_azure_openai(self, mock_azure_chat, sk_service):
        """Test Azure OpenAI configuration."""
        # Create kernel to trigger configuration path
        sk_service.create_kernel("azure_test")

        # Verify AzureChatCompletion was instantiated
        mock_azure_chat.assert_called_once()

    def test_memory_management(self, sk_service):
        """Test memory management functionality."""
        mock_kernel = MagicMock()

        # Test adding to memory
        sk_service.add_to_memory(
            kernel=mock_kernel,
            collection="test_collection",
            key="test_key",
            text="Test text",
        )

        # Test retrieving from memory
        sk_service.get_from_memory(
            kernel=mock_kernel, collection="test_collection", key="test_key"
        )

        # Both operations should not raise exceptions
        assert True

    @pytest.mark.asyncio
    async def test_batch_prompt_execution(self, sk_service):
        """Test batch execution of prompts."""
        mock_kernel = MagicMock()
        mock_result = MagicMock()
        mock_result.value = "Batch response"
        mock_kernel.invoke = AsyncMock(return_value=mock_result)

        prompts = [
            {"template": "Prompt 1", "context": {"input": "test1"}},
            {"template": "Prompt 2", "context": {"input": "test2"}},
            {"template": "Prompt 3", "context": {"input": "test3"}},
        ]

        results = await sk_service.execute_prompt_batch(mock_kernel, prompts)

        assert len(results) == 3
        assert mock_kernel.invoke.call_count == 3

    def test_error_handling(self, sk_service):
        """Test error handling in service methods."""
        # Test with invalid kernel
        with pytest.raises(ValueError):
            sk_service.execute_prompt(None, "test", {})

        # Test with invalid prompt template
        mock_kernel = MagicMock()
        with pytest.raises(ValueError):
            sk_service.execute_prompt(mock_kernel, "", {})

            @pytest.mark.asyncio
            async def test_memory_store_save_and_search_in_memory(self):
                """Test MemoryStore save and search fallback to in-memory when Redis is unavailable."""

                store = MemoryStore(redis_url=None)
                await store.save(
                    collection="test_collection",
                    key="test_key",
                    text="Test memory text",
                    description="Test description",
                    metadata={"foo": "bar"},
                )
                results = await store.search("test_collection", "memory", limit=2)
                assert len(results) == 1
                assert results[0]["text"] == "Test memory text"
                assert results[0]["description"] == "Test description"

            @pytest.mark.asyncio
            async def test_memory_store_recall(self):
                """Test MemoryStore recall returns formatted string."""

                store = MemoryStore(redis_url=None)
                await store.save(
                    collection="recall_collection",
                    key="recall_key",
                    text="Recall memory text",
                    description="Recall description",
                )
                recall_text = await store.recall("recall_collection", "recall", limit=1)
                assert "Relevant information from memory" in recall_text
                assert "Recall memory text" in recall_text

            @pytest.mark.asyncio
            async def test_memory_store_redis_unavailable(monkeypatch):
                """Test MemoryStore gracefully falls back when Redis is unavailable."""

                # Simulate aioredis import failure
                monkeypatch.setattr(
                    "src.services.semantic_kernel_service.aioredis", None
                )
                store = MemoryStore(redis_url="redis://localhost:6379")
                await store.save(
                    collection="redis_collection",
                    key="redis_key",
                    text="Redis fallback text",
                )
                results = await store.search("redis_collection", "fallback")
                assert any("Redis fallback text" in r["text"] for r in results)

            def test_plugin_manager_register_and_get_function(self):
                """Test PluginManager register_plugin and get_function."""

                plugin_manager = PluginManager()
                mock_plugin = MagicMock()
                mock_plugin.functions = {"func1": "function_obj"}
                plugin_manager.register_plugin("kernel1", "pluginA", mock_plugin)
                func = plugin_manager.get_function("kernel1", "pluginA-func1")
                assert func == "function_obj"
                func_partial = plugin_manager.get_function("kernel1", "func1")
                assert func_partial == "function_obj"

            @pytest.mark.asyncio
            async def test_semantic_kernel_service_create_function_from_prompt(
                sk_service,
            ):
                """Test creating a function from a prompt template."""
                mock_kernel = MagicMock()
                sk_service.kernels["default"] = mock_kernel
                mock_kernel.create_function_from_prompt.return_value = "mock_function"
                function = await sk_service.create_function_from_prompt(
                    kernel_name="default",
                    function_name="test_func",
                    prompt_template="Test prompt",
                )
                assert function == "mock_function"

            @pytest.mark.asyncio
            async def test_semantic_kernel_service_execute_function_with_string(
                sk_service,
            ):
                """Test execute_function with function name string."""
                mock_kernel = MagicMock()
                mock_func = MagicMock()
                mock_result = MagicMock()
                mock_result.value = "Function result"
                sk_service.kernels["default"] = mock_kernel
                sk_service.plugin_manager.functions["default"] = {
                    "plugin-func": mock_func
                }
                mock_kernel.invoke = AsyncMock(return_value=mock_result)
                result = await sk_service.execute_function(
                    kernel_name="default",
                    function="func",
                    arguments={"input": "test"},
                )
                assert result == "Function result"

            @pytest.mark.asyncio
            async def test_semantic_kernel_service_execute_function_with_kernel_function(
                sk_service,
            ):
                """Test execute_function with KernelFunction object."""
                mock_kernel = MagicMock()
                mock_func = MagicMock()
                mock_result = MagicMock()
                mock_result.value = "Direct function result"
                sk_service.kernels["default"] = mock_kernel
                mock_kernel.invoke = AsyncMock(return_value=mock_result)
                result = await sk_service.execute_function(
                    kernel_name="default",
                    function=mock_func,
                    arguments={"input": "test"},
                )
                assert result == "Direct function result"
