import pytest
import asyncio
from unittest import mock
from azure.core.exceptions import AzureError
from src.services.azure_services import AzureServices, AzureConfig


@pytest.fixture
def valid_config():
    return AzureConfig(
        openai_endpoint="https://valid.openai.azure.com",
        openai_api_key="A" * 32,
        cosmos_endpoint="https://valid.cosmos.azure.com",
        cosmos_key="cosmos-key",
        storage_connection_string="DefaultEndpointsProtocol=https;AccountName=test;AccountKey=test;",
        keyvault_url="https://valid.vault.azure.net",
        application_insights_key="app-insights-key",
    )


@pytest.mark.asyncio
async def test_initialize_success(monkeypatch, valid_config):
    monkeypatch.setattr(
        "src.services.azure_services.configure_azure_monitor", lambda **kwargs: None
    )
    monkeypatch.setattr("src.services.azure_services.SecretClient", mock.Mock())
    monkeypatch.setattr("src.services.azure_services.CosmosClient", mock.Mock())
    monkeypatch.setattr("src.services.azure_services.BlobServiceClient", mock.Mock())
    svc = AzureServices(valid_config)
    await svc.initialize()
    assert svc._telemetry_enabled is True
    assert svc._keyvault_client is not None
    assert svc._cosmos_client is not None
    assert svc._blob_service_client is not None


@pytest.mark.asyncio
async def test_initialize_missing_openai(monkeypatch, valid_config):
    config = valid_config
    config.openai_endpoint = ""
    svc = AzureServices(config)
    with pytest.raises(
        ValueError, match="Azure OpenAI endpoint and API key are required"
    ):
        await svc.initialize()


@pytest.mark.asyncio
async def test_initialize_invalid_openai_url(monkeypatch, valid_config):
    config = valid_config
    config.openai_endpoint = "invalid-url"
    svc = AzureServices(config)
    with pytest.raises(
        ValueError, match="Azure OpenAI endpoint must be a valid HTTPS URL"
    ):
        await svc.initialize()


@pytest.mark.asyncio
async def test_initialize_short_api_key(monkeypatch, valid_config):
    config = valid_config
    config.openai_api_key = "short"
    svc = AzureServices(config)
    with pytest.raises(ValueError, match="Azure OpenAI API key appears to be invalid"):
        await svc.initialize()


@pytest.mark.asyncio
async def test_initialize_azureerror(monkeypatch, valid_config):
    monkeypatch.setattr(
        "src.services.azure_services.configure_azure_monitor",
        lambda **kwargs: (_ for _ in ()).throw(AzureError("fail")),
    )
    svc = AzureServices(valid_config)
    with pytest.raises(AzureError):
        await svc.initialize()


@pytest.mark.asyncio
async def test_initialize_keyvault_connection_failure(monkeypatch, valid_config):
    class FakeSecretClient:
        def list_properties_of_secrets(self, max_page_size):
            raise Exception("KeyVault test fail")

    monkeypatch.setattr(
        "src.services.azure_services.SecretClient", lambda **kwargs: FakeSecretClient()
    )
    monkeypatch.setattr(
        "src.services.azure_services.configure_azure_monitor", lambda **kwargs: None
    )
    monkeypatch.setattr("src.services.azure_services.CosmosClient", mock.Mock())
    monkeypatch.setattr("src.services.azure_services.BlobServiceClient", mock.Mock())
    svc = AzureServices(valid_config)
    await svc.initialize()
    assert svc._keyvault_client is not None


@pytest.mark.asyncio
async def test_initialize_cosmos_connection_failure(monkeypatch, valid_config):
    class FakeCosmosClient:
        def list_databases(self, max_item_count):
            raise Exception("Cosmos test fail")

    monkeypatch.setattr(
        "src.services.azure_services.CosmosClient", lambda *a, **kw: FakeCosmosClient()
    )
    monkeypatch.setattr(
        "src.services.azure_services.configure_azure_monitor", lambda **kwargs: None
    )
    monkeypatch.setattr("src.services.azure_services.SecretClient", mock.Mock())
    monkeypatch.setattr("src.services.azure_services.BlobServiceClient", mock.Mock())
    svc = AzureServices(valid_config)
    await svc.initialize()
    assert svc._cosmos_client is not None


@pytest.mark.asyncio
async def test_initialize_blob_connection_failure(monkeypatch, valid_config):
    class FakeBlobServiceClient:
        def list_containers(self, max_results):
            raise Exception("Blob test fail")

        @classmethod
        def from_connection_string(cls, conn_str):
            return cls()

    monkeypatch.setattr(
        "src.services.azure_services.BlobServiceClient", FakeBlobServiceClient
    )
    monkeypatch.setattr(
        "src.services.azure_services.configure_azure_monitor", lambda **kwargs: None
    )
    monkeypatch.setattr("src.services.azure_services.SecretClient", mock.Mock())
    monkeypatch.setattr("src.services.azure_services.CosmosClient", mock.Mock())
    svc = AzureServices(valid_config)
    await svc.initialize()
    assert svc._blob_service_client is not None
