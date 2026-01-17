"""
Logging middleware for request/response tracking
"""

import logging
import time
import uuid

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for comprehensive request/response logging"""

    async def dispatch(self, request: Request, call_next):
        # Generate request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # Start timer
        start_time = time.time()

        # Log request
        await self.log_request(request, request_id)

        try:
            # Process request
            response = await call_next(request)

            # Calculate processing time
            process_time = time.time() - start_time

            # Log response
            await self.log_response(request, response, process_time, request_id)

            # Add headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = str(process_time)

            return response

        except Exception as e:
            # Log exception
            process_time = time.time() - start_time
            await self.log_exception(request, e, process_time, request_id)
            raise

    async def log_request(self, request: Request, request_id: str):
        """Log incoming request details"""
        try:
            log_data = {
                "request_id": request_id,
                "method": request.method,
                "url": str(request.url),
                "client_ip": request.client.host if request.client else None,
                "user_agent": request.headers.get("user-agent"),
                "content_type": request.headers.get("content-type"),
                "query_params": dict(request.query_params),
                "path_params": request.path_params,
            }

            # Add user info if available
            if hasattr(request.state, "user"):
                user = request.state.user
                if isinstance(user, dict):
                    log_data["user_id"] = user.get("user_id")
                elif hasattr(user, "user_id"):
                    log_data["user_id"] = user.user_id

            logger.info(
                f"Request: {request.method} {request.url.path}",
                extra={"log_data": log_data},
            )

        except Exception as e:
            logger.error(f"Error logging request: {str(e)}")

    async def log_response(
        self, request: Request, response: Response, process_time: float, request_id: str
    ):
        """Log response details"""
        try:
            log_data = {
                "request_id": request_id,
                "method": request.method,
                "url": str(request.url),
                "status_code": response.status_code,
                "process_time": process_time,
                "response_size": self.get_response_size(response),
                "content_type": response.headers.get("content-type"),
            }

            # Add user info if available
            if hasattr(request.state, "user"):
                user = request.state.user
                if isinstance(user, dict):
                    log_data["user_id"] = user.get("user_id")
                elif hasattr(user, "user_id"):
                    log_data["user_id"] = user.user_id

            # Determine log level based on status code
            if response.status_code >= 500:
                log_level = "error"
            elif response.status_code >= 400:
                log_level = "warning"
            else:
                log_level = "info"

            msg = "Response: %s %s -> %s (%.3fs)" % (
                request.method,
                request.url.path,
                response.status_code,
                process_time,
            )
            getattr(logger, log_level)(msg, extra={"log_data": log_data})

        except Exception as e:
            logger.error(f"Error logging response: {str(e)}")

    async def log_exception(
        self,
        request: Request,
        exception: Exception,
        process_time: float,
        request_id: str,
    ):
        """Log exception details"""
        log_data = {
            "request_id": request_id,
            "method": request.method,
            "url": str(request.url),
            "exception_type": type(exception).__name__,
            "exception_message": str(exception),
            "process_time": process_time,
        }

        # Add user info if available
        if hasattr(request.state, "user"):
            user = request.state.user
            if isinstance(user, dict):
                log_data["user_id"] = user.get("user_id")
            elif hasattr(user, "user_id"):
                log_data["user_id"] = user.user_id

        logger.error(
            f"Exception in {request.method} {request.url.path}: {str(exception)}",
            extra={"log_data": log_data},
            exc_info=True,
        )

    def get_response_size(self, response: Response) -> int:
        """Calculate response size in bytes"""
        try:
            if hasattr(response, "body"):
                return len(response.body)
            return 0
        except (TypeError, AttributeError) as e:
            logger.debug(f"Could not calculate response size: {e}")
            return 0
