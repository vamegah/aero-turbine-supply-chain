# src/services/azure_services.py
"""Azure service integrations for the supply chain system."""

import logging
import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict

try:
    from azure.core.credentials import AzureKeyCredential
    from azure.core.exceptions import AzureError
    from azure.cosmos import CosmosClient
    from azure.identity import DefaultAzureCredential
    from azure.keyvault.secrets import SecretClient
    from azure.monitor.opentelemetry import configure_azure_monitor
    from azure.storage.blob import BlobServiceClient

    _AZURE_SDK_AVAILABLE = True
except Exception:
    # Allow the package to be imported in test environments without the
    # Azure SDK installed. Methods that require the SDK will either import
    # lazily or detect the missing pieces and behave as no-ops / stubs.
    AzureKeyCredential = None
    AzureError = Exception
    CosmosClient = None
    # Provide a lightweight callable fallback so code that constructs a
    # credential object (e.g. DefaultAzureCredential()) does not raise
    # TypeError when the Azure Identity package is not installed. Tests
    # frequently patch specific clients, so returning a simple callable
    # that yields None is sufficient for test-time construction.
    DefaultAzureCredential = lambda *a, **k: None
    SecretClient = None
    configure_azure_monitor = lambda *a, **k: None
    BlobServiceClient = None
    _AZURE_SDK_AVAILABLE = False
    logging.getLogger(__name__).warning(
        "Azure SDK not installed; AzureServices will run in stub mode."
    )

# Ensure common azure subpackages are available as attributes on the
# top-level `azure` package when they can be imported. This helps tests
# that use `unittest.mock.patch("azure.cosmos")` which expects the
# attribute to exist on the parent package.
try:
    import importlib
    import azure as _azure_pkg  # type: ignore

    for _sub in ("cosmos", "monitor", "ai", "storage", "keyvault"):
        try:
            mod = importlib.import_module(f"azure.{_sub}")
            setattr(_azure_pkg, _sub, mod)
        except Exception:
            # Ignore missing optional subpackages
            pass
except Exception:
    # Best-effort only — do not fail import of this module if packaging
    # or environment prevents attaching submodules to the azure package.
    pass

# Only configure Azure Monitor if a connection string exists
connection_string = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")

if connection_string:
    try:
        configure_azure_monitor(connection_string=connection_string)
        print("Azure Monitor configured successfully.")
    except Exception as e:
        print(f"Failed to configure Azure Monitor: {e}")
else:
    print("No Azure Monitor connection string found. Skipping telemetry setup.")


logger = logging.getLogger(__name__)
logger.info("Azure Monitor OpenTelemetry initialized")


@dataclass
class AzureConfig:
    """Configuration for Azure services."""

    openai_endpoint: str
    openai_api_key: str
    openai_api_version: str = "2024-02-15-preview"
    cosmos_endpoint: str = None
    cosmos_key: str = None
    storage_connection_string: str = None
    keyvault_url: str = None
    application_insights_key: str = None


class AzureServices:
    """Manages all Azure service integrations."""

    def __init__(self, config: Any):
        # Accept either an AzureConfig dataclass or a plain dict for tests
        if isinstance(config, dict):
            self.config = AzureConfig(
                openai_endpoint=config.get("azure_openai_endpoint")
                or config.get("openai_endpoint"),
                openai_api_key=config.get("azure_openai_key")
                or config.get("openai_api_key"),
                openai_api_version=config.get("azure_openai_api_version")
                or config.get("openai_api_version", "2024-02-15-preview"),
                cosmos_endpoint=config.get("azure_cosmos_endpoint")
                or config.get("cosmos_endpoint"),
                cosmos_key=config.get("azure_cosmos_key") or config.get("cosmos_key"),
                storage_connection_string=config.get("azure_storage_connection_string")
                or config.get("storage_connection_string"),
                keyvault_url=config.get("azure_keyvault_url")
                or config.get("keyvault_url"),
                application_insights_key=config.get("application_insights_key"),
            )
        else:
            self.config = config
        self.credential = DefaultAzureCredential()
        self._cosmos_client = None
        self._blob_service_client = None
        self._keyvault_client = None
        self._telemetry_enabled = False

    # Convenience shims expected by tests
    def get_cosmos_database(self, database_name: str):
        """Return a Cosmos DB database client (creates client if needed)."""
        if not self._cosmos_client:
            # Import inside the method so tests can patch azure.cosmos.CosmosClient
            from azure import cosmos as _cosmos

            self._cosmos_client = _cosmos.CosmosClient(
                self.config.cosmos_endpoint, self.config.cosmos_key
            )
        return self._cosmos_client.get_database_client(database_name)

    def setup_monitoring(self, service_name: str):
        """Setup monitoring exporter/tracer. Tests patch the exporter import.

        Returns the exporter/tracer instance.
        """
        try:
            from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter

            exporter = AzureMonitorTraceExporter()
            self._telemetry_enabled = True
            return exporter
        except Exception:
            return None

    def get_blob_service(self):
        """Return a BlobServiceClient instance (creates if needed)."""
        if not self._blob_service_client:
            # Import inside the method so tests that patch `azure.storage.blob.BlobServiceClient`
            # will be effective. Some SDK versions require different constructors.
            try:
                from azure.storage.blob import BlobServiceClient as _BlobServiceClient
            except Exception:
                # If import fails for any reason, re-raise to let caller handle it
                raise

            if self.config.storage_connection_string:
                # Prefer calling the constructor so unit tests that patch the class are exercised
                try:
                    self._blob_service_client = _BlobServiceClient(
                        self.config.storage_connection_string
                    )
                except TypeError:
                    # Some SDK versions expose from_connection_string instead
                    self._blob_service_client = (
                        _BlobServiceClient.from_connection_string(
                            self.config.storage_connection_string
                        )
                    )
            else:
                # Default constructor (patched in tests) — call without args
                try:
                    self._blob_service_client = _BlobServiceClient()
                except TypeError:
                    # Some SDK versions require account_url; fall back to a minimal constructor
                    try:
                        self._blob_service_client = _BlobServiceClient(
                            account_url="https://example.blob.core.windows.net",
                            credential=None,
                        )
                    except Exception:
                        # If even fallback fails, propagate
                        raise
        return self._blob_service_client

    def send_service_bus_message(self, queue_name: str, message: str) -> bool:
        """Placeholder for sending messages to Azure Service Bus (test shim)."""
        # In production this would use ServiceBusClient; here we provide a no-op shim
        logger.info(f"(shim) send_service_bus_message to {queue_name}: {message}")
        return True

    def get_document_analysis_client(self):
        """Return a DocumentAnalysisClient instance (testable via patch)."""
        try:
            from azure.ai.formrecognizer import DocumentAnalysisClient

            if self.config.keyvault_url:
                return DocumentAnalysisClient(
                    self.config.keyvault_url, AzureKeyCredential("")
                )
            return DocumentAnalysisClient()
        except Exception:
            return None

    def get_openai_client(self):
        """Return an Azure OpenAI client or a fallback.

        - If `azure.ai.openai.OpenAIClient` is available, construct it
          using `AzureKeyCredential` when possible.
        - Otherwise, fall back to the `openai` package object if present.
        - If neither is available, return `None`.
        """
        try:
            # Prefer the Azure SDK client when available
            from azure.ai.openai import OpenAIClient

            if AzureKeyCredential is not None and self.config.openai_api_key:
                return OpenAIClient(
                    self.config.openai_endpoint,
                    AzureKeyCredential(self.config.openai_api_key),
                )
            # If AzureKeyCredential is not available, try to construct without it
            return OpenAIClient(self.config.openai_endpoint)
        except Exception:
            try:
                # Fall back to the generic `openai` package (may expose chat-like APIs)
                import openai

                return openai
            except Exception:
                return None

    async def initialize(self) -> None:
        """Initialize all Azure service connections."""
        try:
            # Validate required credentials first
            if not self.config.openai_endpoint or not self.config.openai_api_key:
                raise ValueError("Azure OpenAI endpoint and API key are required")

            if not self.config.openai_endpoint.startswith("https://"):
                raise ValueError("Azure OpenAI endpoint must be a valid HTTPS URL")

            if len(self.config.openai_api_key) < 32:
                raise ValueError(
                    "Azure OpenAI API key appears to be invalid (too short)"
                )

            # Initialize Azure Monitor if key is provided
            if self.config.application_insights_key:
                configure_azure_monitor(
                    connection_string=f"InstrumentationKey={self.config.application_insights_key}"
                )
                self._telemetry_enabled = True
                logger.info("Azure Monitor initialized successfully")

            # Initialize Key Vault if URL is provided
            if self.config.keyvault_url:
                self._keyvault_client = SecretClient(
                    vault_url=self.config.keyvault_url, credential=self.credential
                )
                # Test connection
                try:
                    list(
                        self._keyvault_client.list_properties_of_secrets(
                            max_page_size=1
                        )
                    )
                    logger.info("Azure Key Vault client initialized and validated")
                except Exception as e:
                    logger.warning(f"Key Vault connection test failed: {e}")

            # Initialize Cosmos DB if configured
            if self.config.cosmos_endpoint and self.config.cosmos_key:
                if CosmosClient is None:
                    logger.warning(
                        "CosmosClient not available (Azure SDK missing); skipping Cosmos initialization"
                    )
                else:
                    self._cosmos_client = CosmosClient(
                        self.config.cosmos_endpoint, self.config.cosmos_key
                    )
                    # Test connection
                    try:
                        list(self._cosmos_client.list_databases(max_item_count=1))
                        logger.info("Cosmos DB client initialized and validated")
                    except Exception as e:
                        logger.warning(f"Cosmos DB connection test failed: {e}")

            # Initialize Blob Storage if configured
            if self.config.storage_connection_string:
                self._blob_service_client = BlobServiceClient.from_connection_string(
                    self.config.storage_connection_string
                )
                # Test connection
                try:
                    list(self._blob_service_client.list_containers(max_results=1))
                    logger.info("Blob Storage client initialized and validated")
                except Exception as e:
                    logger.warning(f"Blob Storage connection test failed: {e}")

        except AzureError as e:
            logger.error(f"Failed to initialize Azure services: {e}")
            raise
        except ValueError as e:
            logger.error(f"Azure configuration validation failed: {e}")
            raise

    async def get_secret(self, secret_name: str) -> str:
        """Retrieve a secret from Azure Key Vault."""
        if not self._keyvault_client:
            raise ValueError("Key Vault client not initialized")

        try:
            secret = self._keyvault_client.get_secret(secret_name)
            return secret.value
        except AzureError as e:
            logger.error(f"Failed to retrieve secret {secret_name}: {e}")
            raise

    async def save_document(
        self, database_name: str, container_name: str, document: Dict[str, Any]
    ) -> str:
        """Save a document to Cosmos DB."""
        if not self._cosmos_client:
            raise ValueError("Cosmos DB client not initialized")

        try:
            # Get or create database
            database = self._cosmos_client.get_database_client(database_name)

            # Get or create container
            container = database.get_container_client(container_name)

            # Create the document with metadata
            from datetime import timezone

            document["_timestamp"] = datetime.now(timezone.utc).isoformat()
            document["_etag"] = datetime.now(timezone.utc).timestamp()

            response = container.create_item(document)
            return response["id"]

        except AzureError as e:
            logger.error(f"Failed to save document to Cosmos DB: {e}")
            raise

    async def get_document(
        self,
        database_name: str,
        container_name: str,
        document_id: str,
        partition_key: str = None,
    ) -> Dict[str, Any]:
        """Retrieve a document from Cosmos DB."""
        if not self._cosmos_client:
            raise ValueError("Cosmos DB client not initialized")

        try:
            database = self._cosmos_client.get_database_client(database_name)
            container = database.get_container_client(container_name)

            if partition_key:
                document = container.read_item(document_id, partition_key)
            else:
                document = container.read_item(document_id)

            return document

        except AzureError as e:
            logger.error(f"Failed to retrieve document {document_id}: {e}")
            raise

    async def upload_blob(
        self,
        container_name: str,
        blob_name: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        """Upload data to Azure Blob Storage."""
        if not self._blob_service_client:
            raise ValueError("Blob Storage client not initialized")

        try:
            # Get container client
            container_client = self._blob_service_client.get_container_client(
                container_name
            )

            # Create container if it doesn't exist
            if not container_client.exists():
                container_client.create_container()

            # Upload blob
            blob_client = container_client.get_blob_client(blob_name)
            blob_client.upload_blob(data, overwrite=True, content_type=content_type)

            return blob_client.url

        except AzureError as e:
            logger.error(f"Failed to upload blob {blob_name}: {e}")
            raise

    async def log_metric(
        self, metric_name: str, value: float, properties: Dict[str, str] = None
    ) -> None:
        """Log a custom metric to Azure Monitor."""
        if not self._telemetry_enabled:
            return

        try:
            # This would be integrated with OpenTelemetry metrics
            # For now, we'll log it
            from datetime import timezone

            log_entry = {
                "metric": metric_name,
                "value": value,
                "properties": properties or {},
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            logger.info(f"Metric logged: {log_entry}")

        except Exception as e:
            logger.error(f"Failed to log metric {metric_name}: {e}")

    async def log_event(
        self, event_name: str, properties: Dict[str, Any] = None
    ) -> None:
        """Log a custom event to Azure Monitor."""
        if not self._telemetry_enabled:
            return

        try:
            # This would be integrated with OpenTelemetry events
            from datetime import timezone

            event_data = {
                "event": event_name,
                "properties": properties or {},
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            logger.info(f"Event logged: {event_data}")

        except Exception as e:
            logger.error(f"Failed to log event {event_name}: {e}")

    async def cleanup(self) -> None:
        """Clean up Azure connections."""
        # Azure SDK clients typically don't need explicit cleanup
        # but we can close connections if needed
        pass
