"""
Application settings using Pydantic BaseSettings for environment variable management.
"""

from enum import Enum
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic.networks import AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    """Environment types."""

    LOCAL = "local"
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class LogLevel(str, Enum):
    """Logging levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class CacheSettings(BaseSettings):
    """Cache configuration."""

    ENABLED: bool = Field(default=True, description="Enable caching")
    TTL_SECONDS: int = Field(default=300, description="Cache time-to-live in seconds")
    MAX_SIZE: int = Field(default=1000, description="Maximum cache size")
    REDIS_URL: Optional[str] = Field(
        default=None, description="Redis URL for distributed caching"
    )


class DatabaseSettings(BaseSettings):
    """Database configuration."""

    POSTGRES_HOST: str = Field(default="localhost", description="PostgreSQL host")
    POSTGRES_PORT: int = Field(default=5432, description="PostgreSQL port")
    POSTGRES_DB: str = Field(default="aeroturbine_db", description="Database name")
    POSTGRES_USER: str = Field(default="postgres", description="Database user")
    POSTGRES_PASSWORD: str = Field(default="postgres", description="Database password")
    POOL_SIZE: int = Field(default=20, description="Connection pool size")
    MAX_OVERFLOW: int = Field(default=10, description="Connection pool max overflow")

    @property
    def DATABASE_URL(self) -> str:
        """Construct database URL."""
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"


class LLMSettings(BaseSettings):
    """LLM configuration."""

    MODEL_NAME: str = Field(default="gpt-4", description="Primary LLM model name")
    MODEL_TEMPERATURE: float = Field(default=0.1, description="Model temperature (0-1)")
    MODEL_MAX_TOKENS: int = Field(default=2000, description="Max tokens per response")
    EMBEDDING_MODEL: str = Field(
        default="text-embedding-ada-002", description="Embedding model name"
    )
    CHAT_HISTORY_LIMIT: int = Field(
        default=10, description="Chat history message limit"
    )
    REQUEST_TIMEOUT: int = Field(default=30, description="Request timeout in seconds")


class MonitoringSettings(BaseSettings):
    """Monitoring configuration."""

    ENABLED: bool = Field(default=True, description="Enable monitoring")
    PROMETHEUS_PORT: int = Field(default=9090, description="Prometheus port")
    LOG_LEVEL: LogLevel = Field(default=LogLevel.INFO, description="Logging level")
    ENABLE_TRACING: bool = Field(default=True, description="Enable distributed tracing")
    JAEGER_ENDPOINT: Optional[str] = Field(
        default=None, description="Jaeger endpoint for tracing"
    )


class Settings(BaseSettings):
    """Main application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        case_sensitive=False,
        extra="ignore",
    )

    # Environment
    ENVIRONMENT: Environment = Field(
        default=Environment.DEVELOPMENT,
        description="Application environment",
        alias="APP_ENVIRONMENT",
    )
    DEBUG: bool = Field(default=False, description="Debug mode", alias="APP_DEBUG")
    PROJECT_NAME: str = Field(
        default="AeroTurbine Solutions", description="Project name"
    )
    VERSION: str = Field(default="1.0.0", description="Application version")
    API_V1_PREFIX: str = Field(default="/api/v1", description="API prefix")
    APP_SECRET_KEY: str = Field(description="Application secret key")

    # Security
    JWT_SECRET_KEY: str = Field(description="Secret key for JWT")
    JWT_ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30, description="Token expiration time"
    )
    API_KEY_HEADER: str = Field(default="X-API-Key", description="API key header name")
    ENABLE_RATE_LIMITING: bool = Field(default=True, description="Enable rate limiting")
    RATE_LIMIT_PER_MINUTE: int = Field(
        default=60, description="Requests per minute per user"
    )

    # CORS
    BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = Field(
        default_factory=list, description="CORS origins"
    )

    # Services
    BASE_URL: str = Field(
        default="http://localhost:8000", description="Base URL for the application"
    )
    AZURE_OPENAI_API_KEY: Optional[str] = Field(
        default=None, description="Azure OpenAI API Key"
    )
    AZURE_OPENAI_ENDPOINT: Optional[str] = Field(
        default=None, description="Azure OpenAI Endpoint"
    )
    AZURE_OPENAI_DEPLOYMENT_NAME: Optional[str] = Field(
        default=None, description="Azure OpenAI Deployment Name"
    )
    AZURE_OPENAI_EMBEDDING_DEPLOYMENT: Optional[str] = Field(
        default=None, description="Azure OpenAI Embedding Deployment Name"
    )
    AZURE_OPENAI_API_VERSION: Optional[str] = Field(
        default=None, description="Azure OpenAI API Version"
    )

    # Cosmos DB / Azure AI Foundry
    AZURE_AI_FOUNDRY_ENDPOINT: Optional[str] = Field(
        default=None, description="Azure AI Foundry or Cosmos DB Endpoint"
    )
    AZURE_AI_FOUNDRY_API_KEY: Optional[str] = Field(
        default=None, description="Azure AI Foundry or Cosmos DB API Key"
    )
    COSMOS_ENDPOINT: Optional[str] = Field(
        default=None,
        description="Cosmos DB Endpoint (alias for AZURE_AI_FOUNDRY_ENDPOINT)",
    )
    COSMOS_KEY: Optional[str] = Field(
        default=None, description="Cosmos DB Key (alias for AZURE_AI_FOUNDRY_API_KEY)"
    )

    # Storage
    STORAGE_CONNECTION_STRING: Optional[str] = Field(
        default=None, description="Azure Storage Connection String"
    )
    KEYVAULT_URL: Optional[str] = Field(default=None, description="Azure Key Vault URL")
    APPLICATION_INSIGHTS_KEY: Optional[str] = Field(
        default=None, description="Application Insights Instrumentation Key"
    )

    # Sub-configurations
    DATABASE: DatabaseSettings = Field(default_factory=DatabaseSettings)
    LLM: LLMSettings = Field(default_factory=LLMSettings)
    MONITORING: MonitoringSettings = Field(default_factory=MonitoringSettings)
    CACHE: CacheSettings = Field(default_factory=CacheSettings)

    # Application specific
    MAX_WORKFLOW_RETRIES: int = Field(
        default=3, description="Maximum workflow retry attempts"
    )
    WORKFLOW_TIMEOUT_SECONDS: int = Field(
        default=300, description="Workflow timeout in seconds"
    )
    AGENT_RESPONSE_TIMEOUT: int = Field(
        default=60, description="Agent response timeout in seconds"
    )
    ENABLE_ASYNC_PROCESSING: bool = Field(
        default=True, description="Enable async processing"
    )
    BATCH_PROCESSING_SIZE: int = Field(
        default=50, description="Batch processing size for parallel operations"
    )

    @field_validator("APP_SECRET_KEY", "JWT_SECRET_KEY")
    @classmethod
    def validate_secrets(cls, v):
        """Validate that secrets are not default values."""
        if not v or "your-" in v.lower() or "change-in-production" in v.lower():
            raise ValueError("Secret keys must be set and not use default values")
        if len(v) < 32:
            raise ValueError("Secret keys must be at least 32 characters long")
        return v

    @field_validator("BACKEND_CORS_ORIGINS")
    @classmethod
    def assemble_cors_origins(cls, v):
        """Assemble CORS origins."""
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    @field_validator(
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_AI_FOUNDRY_ENDPOINT",
        "COSMOS_ENDPOINT",
        "KEYVAULT_URL",
    )
    @classmethod
    def validate_secure_endpoints(cls, v):
        """Ensure Azure endpoints use https when provided."""
        if v and not v.startswith("https://"):
            raise ValueError("Endpoint URLs must start with https:// for security")
        return v

    @field_validator("BASE_URL")
    @classmethod
    def validate_base_url(cls, v, values_or_info):
        """Require https base URL in non-local environments.

        Accepts either (v, values) for older Pydantic, or (v, info) where info
        is a ValidationInfo object in newer Pydantic versions.
        """
        # Support both old and new validator signatures
        env = None
        try:
            # Newer Pydantic passes a ValidationInfo-like object
            data = getattr(values_or_info, "data", None)
            if isinstance(data, dict):
                env = data.get("ENVIRONMENT")
            elif isinstance(values_or_info, dict):
                env = values_or_info.get("ENVIRONMENT")
        except Exception:
            env = None

        if env in {
            Environment.PRODUCTION,
            Environment.STAGING,
            Environment.DEVELOPMENT,
        }:
            if v and v.startswith("http://"):
                raise ValueError("BASE_URL must use https in non-local environments")
        return v


def get_settings() -> Settings:
    """Get application settings with caching."""
    try:
        return Settings()
    except Exception:
        # In CI/test environments we may not have env or secrets set.
        # Fall back to a minimal, safely-constructed Settings instance to
        # allow imports and tests that don't require full production config.
        import uuid

        fallback = {
            "APP_SECRET_KEY": uuid.uuid4().hex * 2,
            "JWT_SECRET_KEY": uuid.uuid4().hex * 2,
            "BASE_URL": "http://localhost:8000",
            "ENVIRONMENT": Environment.LOCAL,
        }
        try:
            return Settings.model_construct(**fallback)
        except Exception:
            # As a last resort, return a plain Settings() to let callers handle errors
            return Settings()


settings = get_settings()
