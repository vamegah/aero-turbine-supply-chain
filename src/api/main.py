"""
FastAPI application setup with middleware and routers
"""

import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .endpoints import bom_endpoints, monitoring_endpoints, workflow_endpoints
from .middleware.authentication import AuthenticationMiddleware
from .middleware.error_handling import ErrorHandlingMiddleware
from .middleware.logging import LoggingMiddleware

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle"""
    # Startup
    logger.info("Starting AeroTurbine Solutions API")

    # Initialize connections, load models, etc.
    from src.services.azure_services import AzureConfig, AzureServices
    from src.services.semantic_kernel_service import SemanticKernelService

    try:
        # Initialize Azure services if configured
        azure_config = AzureConfig(
            openai_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", ""),
            openai_api_key=os.getenv("AZURE_OPENAI_API_KEY", ""),
            cosmos_endpoint=os.getenv("COSMOS_ENDPOINT"),
            cosmos_key=os.getenv("COSMOS_KEY"),
            storage_connection_string=os.getenv("STORAGE_CONNECTION_STRING"),
            keyvault_url=os.getenv("KEYVAULT_URL"),
            application_insights_key=os.getenv("APPLICATION_INSIGHTS_KEY"),
        )

        # Only initialize if we have minimum required config
        if azure_config.openai_endpoint and azure_config.openai_api_key:
            app.state.azure_services = AzureServices(azure_config)
            await app.state.azure_services.initialize()
            logger.info("Azure services initialized successfully")
        else:
            logger.warning(
                "Azure OpenAI credentials not configured, "
                "running without Azure services"
            )
            app.state.azure_services = None

        # Initialize Semantic Kernel service
        app.state.sk_service = SemanticKernelService(
            config=None  # Use defaults or environment config
        )
        # Note: SemanticKernelService initialization deferred until first use

    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
        # Set services to None but don't fail startup
        app.state.azure_services = None
        app.state.sk_service = None

    yield

    # Shutdown
    logger.info("Shutting down AeroTurbine Solutions API")
    if hasattr(app.state, "azure_services") and app.state.azure_services:
        await app.state.azure_services.cleanup()
    if hasattr(app.state, "sk_service") and app.state.sk_service:
        await app.state.sk_service.cleanup()


def create_app() -> FastAPI:
    """Create and configure FastAPI application"""
    app = FastAPI(
        title="AeroTurbine Solutions API",
        description="Enterprise multi-agent supply chain workflow system",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    # Configure CORS - require explicit configuration in production
    allowed_origins = os.getenv("ALLOWED_ORIGINS", "")
    if allowed_origins == "*":
        logger.warning(
            "CORS configured with wildcard (*) - this is insecure for production"
        )
    origins = [
        origin.strip() for origin in allowed_origins.split(",") if origin.strip()
    ]

    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
            allow_headers=[
                "Content-Type",
                "Authorization",
                "X-API-Key",
                "X-Request-ID",
            ],
        )
    else:
        logger.info("CORS not configured - no origins allowed")

    # Add compression
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # Custom middleware
    app.add_middleware(AuthenticationMiddleware)
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(ErrorHandlingMiddleware)

    # Include routers
    app.include_router(
        workflow_endpoints.router, prefix="/api/v1/workflows", tags=["workflows"]
    )
    app.include_router(bom_endpoints.router, prefix="/api/v1/bom", tags=["bom"])
    app.include_router(
        monitoring_endpoints.router, prefix="/api/v1/monitoring", tags=["monitoring"]
    )

    # Health check endpoint
    @app.get("/health", tags=["health"])
    async def health_check():
        health_status = {
            "status": "healthy",
            "service": "AeroTurbine Solutions API",
            "version": "1.0.0",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "services": {
                "azure_services": bool(app.state.azure_services),
                "semantic_kernel": bool(app.state.sk_service),
            },
        }

        # Check service health
        if app.state.azure_services:
            try:
                # Simple connectivity check
                health_status["services"]["azure_openai"] = bool(
                    app.state.azure_services.config.openai_endpoint
                    and app.state.azure_services.config.openai_api_key
                )
            except Exception:
                health_status["services"]["azure_openai"] = False

        # Determine overall status
        if not any(health_status["services"].values()):
            health_status["status"] = "degraded"

        return health_status

    # Root endpoint
    @app.get("/")
    async def root():
        return {
            "message": "AeroTurbine Solutions API",
            "documentation": "/api/docs",
            "health_check": "/health",
        }

    # Custom exception handlers
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        return JSONResponse(
            status_code=422,
            content={"error": "Validation Error", "details": exc.errors()},
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": "HTTP Exception", "message": exc.detail},
        )

    return app


# Create app instance
app = create_app()
