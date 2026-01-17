"""
Error handling middleware for consistent error responses
"""

import logging
import os
import traceback
from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR

logger = logging.getLogger(__name__)


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Middleware for consistent error handling and responses"""

    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
        except HTTPException as http_exc:
            # FastAPI HTTP exceptions (e.g., 404, 401, etc.)
            return await self.handle_http_exception(request, http_exc)
        except Exception as exc:
            # Unhandled exceptions
            return await self.handle_unhandled_exception(request, exc)

    async def handle_http_exception(
        self, request: Request, exc: HTTPException
    ) -> JSONResponse:
        """Handle HTTP exceptions"""
        error_response = self.create_error_response(
            status_code=exc.status_code,
            error_type="HTTPException",
            message=exc.detail,
            request=request,
        )

        logger.warning(
            f"HTTP Exception: {exc.status_code} - {exc.detail}",
            extra={
                "request_id": getattr(request.state, "request_id", None),
                "url": str(request.url),
                "method": request.method,
            },
        )

        return JSONResponse(status_code=exc.status_code, content=error_response)

    async def handle_unhandled_exception(
        self, request: Request, exc: Exception
    ) -> JSONResponse:
        """Handle unhandled exceptions"""
        # Log the full exception with traceback
        logger.error(
            f"Unhandled exception: {str(exc)}",
            extra={
                "request_id": getattr(request.state, "request_id", None),
                "url": str(request.url),
                "method": request.method,
                "traceback": traceback.format_exc(),
            },
            exc_info=True,
        )

        # Create error response
        error_response = self.create_error_response(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            error_type=type(exc).__name__,
            message="Internal server error",
            request=request,
            include_traceback=False,  # Don't expose traceback in production
        )

        return JSONResponse(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR, content=error_response
        )

    def create_error_response(
        self,
        status_code: int,
        error_type: str,
        message: str,
        request: Request,
        include_traceback: bool = False,
    ) -> Dict[str, Any]:
        """Create standardized error response"""
        error_response = {
            "error": {
                "code": status_code,
                "type": error_type,
                "message": message,
                "timestamp": self.get_current_timestamp(),
                "path": request.url.path,
                "method": request.method,
                "request_id": getattr(request.state, "request_id", None),
            }
        }

        # Add traceback in development mode
        if include_traceback and self.is_development():
            error_response["error"]["traceback"] = traceback.format_exc()

        # Add additional context for certain error types
        if status_code == 422:  # Validation error
            error_response["error"]["validation_details"] = "See details field"

        return error_response

    def get_current_timestamp(self) -> str:
        """Get current timestamp in ISO format"""
        return datetime.now(timezone.utc).isoformat()

    def is_development(self) -> bool:
        """Check if running in development mode"""
        return os.getenv("ENVIRONMENT", "production").lower() == "development"
