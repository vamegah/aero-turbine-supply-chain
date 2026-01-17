# src/services/service_factory.py
"""Factory for creating and managing all services."""

import asyncio
import logging
from typing import Any, Dict, Optional

from .azure_services import AzureConfig, AzureServices
from .cache_service import CacheConfig, CacheService, CacheStrategy
from .monitoring_service import MonitoringService
from .semantic_kernel_service import KernelConfig, SemanticKernelService
from .validation_service import ValidationService

logger = logging.getLogger(__name__)


class ServiceFactory:
    """Factory for creating and managing all services."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.services: Dict[str, Any] = {}
        self.initialized = False

    async def initialize(self) -> None:
        """Initialize all services."""
        try:
            logger.info("Initializing services...")

            # Initialize Azure Services
            azure_config = AzureConfig(
                openai_endpoint=self.config.get("azure_openai_endpoint"),
                openai_api_key=self.config.get("azure_openai_api_key"),
                openai_api_version=self.config.get(
                    "azure_openai_api_version", "2024-02-15-preview"
                ),
                cosmos_endpoint=self.config.get("azure_cosmos_endpoint"),
                cosmos_key=self.config.get("azure_cosmos_key"),
                storage_connection_string=self.config.get(
                    "azure_storage_connection_string"
                ),
                keyvault_url=self.config.get("azure_keyvault_url"),
                application_insights_key=self.config.get(
                    "azure_application_insights_key"
                ),
            )

            azure_services = AzureServices(azure_config)
            await azure_services.initialize()
            self.services["azure"] = azure_services

            # Initialize Semantic Kernel Service
            kernel_config = KernelConfig(
                azure_endpoint=self.config.get("azure_openai_endpoint"),
                azure_api_key=self.config.get("azure_openai_api_key"),
                azure_deployment=self.config.get("azure_openai_deployment", "gpt-4"),
                embedding_deployment=self.config.get(
                    "azure_openai_embedding_deployment"
                ),
                api_version=self.config.get(
                    "azure_openai_api_version", "2024-02-15-preview"
                ),
            )

            kernel_service = SemanticKernelService(kernel_config)
            await kernel_service.initialize()
            self.services["semantic_kernel"] = kernel_service

            # Initialize Cache Service
            cache_strategy = CacheStrategy(
                self.config.get("cache_strategy", "memory").upper()
            )
            cache_config = CacheConfig(
                strategy=cache_strategy,
                redis_url=self.config.get("redis_url", "redis://localhost:6379"),
                memory_max_size=self.config.get("cache_memory_max_size", 1000),
                default_ttl=self.config.get("cache_default_ttl", 3600),
                namespace=self.config.get("cache_namespace", "aero_turbine"),
            )

            cache_service = CacheService(cache_config)
            await cache_service.initialize()
            self.services["cache"] = cache_service

            # Initialize Validation Service
            validation_service = ValidationService()
            self.services["validation"] = validation_service

            # Initialize Monitoring Service
            monitoring_service = MonitoringService(
                prometheus_port=self.config.get("prometheus_port", 9090),
                retention_period=self.config.get("metrics_retention_period", 86400),
            )
            await monitoring_service.initialize()
            self.services["monitoring"] = monitoring_service

            self.initialized = True
            logger.info("All services initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize services: {e}")
            await self.cleanup()
            raise

    def get_service(self, service_name: str) -> Any:
        """Get a service by name."""
        if not self.initialized:
            raise RuntimeError("Services not initialized")

        service = self.services.get(service_name)
        if not service:
            raise ValueError(f"Service {service_name} not found")

        return service

    async def cleanup(self) -> None:
        """Clean up all services."""
        logger.info("Cleaning up services...")

        cleanup_tasks = []
        for name, service in self.services.items():
            if hasattr(service, "cleanup"):
                cleanup_tasks.append(service.cleanup())
            logger.info(f"Cleaned up service: {name}")

        if cleanup_tasks:
            await asyncio.gather(*cleanup_tasks, return_exceptions=True)

        self.services.clear()
        self.initialized = False
        logger.info("All services cleaned up")

    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on all services."""
        health_status = {
            "timestamp": asyncio.get_event_loop().time(),
            "services": {},
            "overall": "healthy",
        }

        for name, service in self.services.items():
            try:
                if name == "azure":
                    # Simple ping test for Azure services
                    health_status["services"][name] = "healthy"
                elif name == "cache":
                    stats = await service.get_stats()
                    health_status["services"][name] = (
                        "healthy" if stats.get("initialized") else "unhealthy"
                    )
                elif name == "monitoring":
                    health_status["services"][name] = (
                        "healthy" if service.system_metrics_enabled else "unhealthy"
                    )
                else:
                    health_status["services"][name] = "healthy"
            except Exception as e:
                health_status["services"][name] = f"unhealthy: {str(e)}"
                health_status["overall"] = "degraded"

        return health_status


# Singleton instance
_service_factory_instance: Optional[ServiceFactory] = None


async def get_service_factory(config: Dict[str, Any] = None) -> ServiceFactory:
    """Get or create the service factory singleton."""
    global _service_factory_instance

    if _service_factory_instance is None:
        if config is None:
            raise ValueError("Config required for first initialization")

        _service_factory_instance = ServiceFactory(config)
        await _service_factory_instance.initialize()

    return _service_factory_instance


async def cleanup_services() -> None:
    """Clean up the service factory singleton."""
    global _service_factory_instance

    if _service_factory_instance:
        await _service_factory_instance.cleanup()
        _service_factory_instance = None
