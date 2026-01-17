"""
Azure-specific configurations for Microsoft AI Foundry and related services.
"""

from enum import Enum
from typing import Any, Dict, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class AzureRegion(str, Enum):
    """Azure regions."""

    EAST_US = "eastus"
    EAST_US_2 = "eastus2"
    WEST_US = "westus"
    WEST_US_2 = "westus2"
    WEST_EUROPE = "westeurope"
    NORTH_EUROPE = "northeurope"
    SOUTHEAST_ASIA = "southeastasia"


class DeploymentType(str, Enum):
    """Azure deployment types."""

    PRODUCTION = "production"
    STAGING = "staging"
    DEVELOPMENT = "development"


class AzureOpenAIConfig(BaseSettings):
    """Azure OpenAI configuration."""

    # API Configuration
    AZURE_OPENAI_ENDPOINT: Optional[str] = Field(
        default=None, description="Azure OpenAI endpoint URL"
    )
    AZURE_OPENAI_API_KEY: Optional[str] = Field(
        default=None, description="Azure OpenAI API key"
    )
    AZURE_OPENAI_API_VERSION: str = Field(
        default="2024-02-01", description="Azure OpenAI API version"
    )

    # Model deployments
    GPT4_DEPLOYMENT_NAME: str = Field(
        default="gpt-4", description="GPT-4 deployment name"
    )
    GPT35_TURBO_DEPLOYMENT_NAME: str = Field(
        default="gpt-35-turbo", description="GPT-3.5 Turbo deployment name"
    )
    EMBEDDING_DEPLOYMENT_NAME: str = Field(
        default="text-embedding-ada-002", description="Embedding model deployment name"
    )

    # Performance settings
    OPENAI_TIMEOUT: int = Field(default=30, description="OpenAI API timeout in seconds")
    MAX_RETRIES: int = Field(
        default=3, description="Maximum retry attempts for API calls"
    )

    # Rate limiting
    REQUESTS_PER_MINUTE: int = Field(
        default=60, description="Requests per minute limit"
    )
    TOKENS_PER_MINUTE: int = Field(default=60000, description="Tokens per minute limit")

    @field_validator("AZURE_OPENAI_ENDPOINT")
    def validate_openai_endpoint(cls, v):
        """Validate endpoint URL."""
        if v and not v.startswith("https://"):
            raise ValueError("Azure OpenAI endpoint must start with https://")
        return v

    @property
    def is_configured(self) -> bool:
        """Check if Azure OpenAI is configured."""
        return bool(self.AZURE_OPENAI_ENDPOINT and self.AZURE_OPENAI_API_KEY)

    # Pydantic V2 config
    model_config = {
        "env_prefix": "AZURE_",
        "extra": "allow",  # allow extra environment variables
    }


class AzureAIFoundryConfig(BaseSettings):
    """Azure AI Foundry configuration."""

    # Foundry configuration
    AI_FOUNDRY_ENDPOINT: Optional[str] = Field(
        default=None, description="Azure AI Foundry endpoint"
    )
    AI_FOUNDRY_API_KEY: Optional[str] = Field(
        default=None, description="Azure AI Foundry API key"
    )
    AI_FOUNDRY_WORKSPACE: str = Field(
        default="aeroturbine-workspace", description="AI Foundry workspace name"
    )

    # Model deployment
    FOUNDRY_DEPLOYMENT_NAME: str = Field(
        default="aeroturbine-supply-chain",
        description="Model deployment name in AI Foundry",
    )
    DEPLOYMENT_TYPE: DeploymentType = Field(
        default=DeploymentType.DEVELOPMENT, description="Deployment type"
    )

    # Monitoring
    ENABLE_FOUNDRY_MONITORING: bool = Field(
        default=True, description="Enable AI Foundry monitoring"
    )
    MONITORING_SAMPLE_RATE: float = Field(
        default=1.0, ge=0.0, le=1.0, description="Monitoring sample rate"
    )

    @property
    def is_configured(self) -> bool:
        """Check if AI Foundry is configured."""
        return bool(self.AI_FOUNDRY_ENDPOINT and self.AI_FOUNDRY_API_KEY)

    @field_validator("AI_FOUNDRY_ENDPOINT")
    def validate_foundry_endpoint(cls, v):
        """Validate AI Foundry endpoint URL."""
        if v and not v.startswith("https://"):
            raise ValueError("AI Foundry endpoint must start with https://")
        return v

    # Pydantic V2 settings
    model_config = {
        "env_prefix": "AZURE_",
        "extra": "allow",  # allow extra environment variables
    }


class AzureCognitiveSearchConfig(BaseSettings):
    """Azure Cognitive Search configuration."""

    SEARCH_ENDPOINT: Optional[str] = Field(
        default=None, description="Azure Cognitive Search endpoint"
    )
    SEARCH_API_KEY: Optional[str] = Field(
        default=None, description="Azure Cognitive Search API key"
    )
    SEARCH_INDEX_NAME: str = Field(
        default="supply-chain-documents", description="Search index name"
    )

    # Index settings
    INDEX_SEMANTIC_CONFIG: str = Field(
        default="supply-chain-config", description="Semantic search configuration name"
    )
    INDEXER_SCHEDULE_MINUTES: int = Field(
        default=60, description="Indexer schedule interval in minutes"
    )

    @property
    def is_configured(self) -> bool:
        """Check if Cognitive Search is configured."""
        return bool(self.SEARCH_ENDPOINT and self.SEARCH_API_KEY)

    @field_validator("SEARCH_ENDPOINT")
    def validate_search_endpoint(cls, v):
        """Validate Cognitive Search endpoint URL."""
        if v and not v.startswith("https://"):
            raise ValueError("Cognitive Search endpoint must start with https://")
        return v

    # Pydantic V2 settings
    model_config = {
        "env_prefix": "AZURE_",
        "extra": "allow",  # Allow extra environment variables without validation errors
    }


class AzureStorageConfig(BaseSettings):
    """Azure Storage configuration."""

    STORAGE_CONNECTION_STRING: Optional[str] = Field(
        default=None, description="Azure Storage connection string"
    )
    STORAGE_CONTAINER: str = Field(
        default="supply-chain-data", description="Storage container name"
    )

    # Blob settings
    BLOB_SAS_TOKEN_DURATION: int = Field(
        default=3600, description="SAS token duration in seconds"
    )
    ENABLE_BLOB_VERSIONING: bool = Field(
        default=True, description="Enable blob versioning"
    )

    @property
    def is_configured(self) -> bool:
        """Check if Storage is configured."""
        return bool(self.STORAGE_CONNECTION_STRING)

    # Pydantic V2 settings
    model_config = {
        "env_prefix": "AZURE_",
        "extra": "allow",  # Allow extra environment variables without raising errors
    }


class AzureEventGridConfig(BaseSettings):
    """Azure Event Grid configuration."""

    EVENT_GRID_TOPIC_ENDPOINT: Optional[str] = Field(
        default=None, description="Event Grid topic endpoint"
    )
    EVENT_GRID_TOPIC_KEY: Optional[str] = Field(
        default=None, description="Event Grid topic key"
    )
    EVENT_GRID_TOPIC_NAME: str = Field(
        default="supply-chain-events", description="Event Grid topic name"
    )

    # Event types
    WORKFLOW_EVENTS: Dict[str, str] = Field(
        default_factory=lambda: {
            "workflow_started": "WorkflowStarted",
            "workflow_completed": "WorkflowCompleted",
            "workflow_failed": "WorkflowFailed",
            "agent_invoked": "AgentInvoked",
            "agent_completed": "AgentCompleted",
        }
    )

    @property
    def is_configured(self) -> bool:
        """Check if Event Grid is configured."""
        return bool(self.EVENT_GRID_TOPIC_ENDPOINT and self.EVENT_GRID_TOPIC_KEY)

    @field_validator("EVENT_GRID_TOPIC_ENDPOINT")
    def validate_event_grid_endpoint(cls, v):
        """Validate Event Grid topic endpoint URL."""
        if v and not v.startswith("https://"):
            raise ValueError("Event Grid topic endpoint must start with https://")
        return v

    # Pydantic V2 settings
    model_config = {
        "env_prefix": "AZURE_",
        "extra": "allow",  # Allow extra environment variables without raising errors
    }


class AzureKeyVaultConfig(BaseSettings):
    """Azure Key Vault configuration."""

    KEY_VAULT_URL: Optional[str] = Field(
        default=None, description="Azure Key Vault URL"
    )
    KEY_VAULT_TENANT_ID: Optional[str] = Field(
        default=None, description="Azure tenant ID for Key Vault"
    )
    KEY_VAULT_CLIENT_ID: Optional[str] = Field(
        default=None, description="Client ID for Key Vault"
    )
    KEY_VAULT_CLIENT_SECRET: Optional[str] = Field(
        default=None, description="Client secret for Key Vault"
    )

    # Secret names
    SECRET_NAMES: Dict[str, str] = Field(
        default_factory=lambda: {
            "openai_api_key": "OpenAI-ApiKey",
            "database_password": "Database-Password",
            "service_bus_connection": "ServiceBus-Connection",
        }
    )

    @property
    def is_configured(self) -> bool:
        """Check if Key Vault is configured."""
        return bool(self.KEY_VAULT_URL and self.KEY_VAULT_TENANT_ID)

    @field_validator("KEY_VAULT_URL")
    def validate_key_vault_url(cls, v):
        """Validate Key Vault URL."""
        if v and not v.startswith("https://"):
            raise ValueError("Key Vault URL must start with https://")
        return v

    # Pydantic V2 settings
    model_config = {
        "env_prefix": "AZURE_",
        "extra": "allow",  # Allows extra env variables without raising errors
    }


class AzureConfig(BaseSettings):
    """Main Azure configuration."""

    # Environment
    AZURE_ENVIRONMENT: str = Field(
        default="AzureCloud", description="Azure environment name"
    )
    AZURE_REGION: str = Field(default="eastus", description="Azure region")
    AZURE_SUBSCRIPTION_ID: Optional[str] = Field(
        default=None, description="Azure subscription ID"
    )
    AZURE_RESOURCE_GROUP: str = Field(
        default="aeroturbine-rg", description="Azure resource group name"
    )

    # Service configurations
    # Replace with your actual nested config classes
    OPENAI: dict = Field(default_factory=dict)
    AI_FOUNDRY: dict = Field(default_factory=dict)
    COGNITIVE_SEARCH: dict = Field(default_factory=dict)
    STORAGE: dict = Field(default_factory=dict)
    EVENT_GRID: dict = Field(default_factory=dict)
    KEY_VAULT: dict = Field(default_factory=dict)

    # Semantic Kernel settings
    SEMANTIC_KERNEL_MEMORY_TYPE: str = Field(
        default="volatile", description="Memory type for Semantic Kernel"
    )
    SEMANTIC_KERNEL_PLUGIN_DIR: str = Field(
        default="plugins", description="Directory for Semantic Kernel plugins"
    )

    # Application Insights
    APP_INSIGHTS_CONNECTION_STRING: Optional[str] = Field(
        default=None, description="Application Insights connection string"
    )
    ENABLE_APP_INSIGHTS: bool = Field(
        default=True, description="Enable Application Insights"
    )

    # Pydantic V2 Config
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "allow",  # allows env variables not explicitly declared
        "env_prefix": "AZURE_",
        "env_nested_delimiter": "__",
    }

    def get_all_configs(self) -> Dict[str, Dict[str, Any]]:
        """Get all Azure configurations as a dictionary."""
        return {
            "openai": self.OPENAI,
            "ai_foundry": self.AI_FOUNDRY,
            "cognitive_search": self.COGNITIVE_SEARCH,
            "storage": self.STORAGE,
            "event_grid": self.EVENT_GRID,
            "key_vault": self.KEY_VAULT,
        }

    def validate_configuration(self) -> Dict[str, bool]:
        """Validate all Azure configurations."""
        return {
            "openai": bool(self.OPENAI),
            "ai_foundry": bool(self.AI_FOUNDRY),
            "cognitive_search": bool(self.COGNITIVE_SEARCH),
            "storage": bool(self.STORAGE),
            "event_grid": bool(self.EVENT_GRID),
            "key_vault": bool(self.KEY_VAULT),
        }


# Default Azure configuration
DEFAULT_AZURE_CONFIG = AzureConfig()
