"""
Authentication middleware for API security
Implements JWT validation, API key authentication, and role-based access
"""

import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import jwt
from fastapi import HTTPException, Request
from fastapi.security import HTTPBearer
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class AuthenticationMiddleware(BaseHTTPMiddleware):
    """Middleware for authenticating API requests"""

    def __init__(self, app):
        super().__init__(app)
        self.security = HTTPBearer()
        self.public_paths = {
            "/health",
            "/api/docs",
            "/api/docs/",
            "/api/redoc",
            "/api/openapi.json",
            "/",
        }

    async def dispatch(self, request: Request, call_next):
        logger.info(f"Checking path: {request.url.path}")
        # Skip authentication for public paths
        if request.url.path in self.public_paths:
            return await call_next(request)

        try:
            # Extract and validate credentials
            credentials = await self.extract_credentials(request)

            if not credentials:
                raise HTTPException(status_code=401, detail="No credentials provided")

            # Validate credentials
            user_info = await self.validate_credentials(credentials)

            # Add user info to request state
            request.state.user = user_info
            request.state.auth_scope = self.get_auth_scope(user_info)

            # Log authentication
            logger.info(
                f"User authenticated: {user_info.get('user_id')}, "
                f"Scope: {request.state.auth_scope}"
            )

            return await call_next(request)

        except HTTPException as e:
            raise e
        except Exception as e:
            logger.error(f"Authentication error: {str(e)}")
            raise HTTPException(status_code=401, detail="Authentication failed")

    async def extract_credentials(self, request: Request) -> Optional[Dict[str, Any]]:
        """Extract credentials from request headers"""
        # Try JWT Bearer token first
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token_parts = auth_header.split(" ", 1)
            if len(token_parts) == 2 and token_parts[1]:
                token = token_parts[1]
                return {"type": "jwt", "token": token}
            return None

        # Try API key
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return {"type": "api_key", "key": api_key}

        # Try service account key
        service_key = request.headers.get("X-Service-Key")
        if service_key:
            return {"type": "service_key", "key": service_key}

        return None

    async def validate_credentials(self, credentials: Dict[str, Any]) -> Dict[str, Any]:
        """Validate credentials and return user info"""
        cred_type = credentials.get("type")

        if cred_type == "jwt":
            return await self.validate_jwt(credentials["token"])
        elif cred_type == "api_key":
            return await self.validate_api_key(credentials["key"])
        elif cred_type == "service_key":
            return await self.validate_service_key(credentials["key"])
        else:
            raise HTTPException(status_code=401, detail="Invalid credential type")

    async def validate_jwt(self, token: str) -> Dict[str, Any]:
        """Validate JWT token"""
        try:
            secret_key = os.getenv("JWT_SECRET_KEY")
            if not secret_key:
                logger.critical(
                    "JWT_SECRET_KEY not configured - authentication disabled"
                )
                raise HTTPException(
                    status_code=500, detail="Authentication not configured"
                )
            algorithm = os.getenv("JWT_ALGORITHM", "HS256")

            payload = jwt.decode(token, secret_key, algorithms=[algorithm])

            # Check expiration
            exp = payload.get("exp")
            if exp and datetime.fromtimestamp(exp, tz=timezone.utc) < datetime.now(
                timezone.utc
            ):
                raise HTTPException(status_code=401, detail="Token expired")

            return {
                "user_id": payload.get("sub"),
                "email": payload.get("email"),
                "roles": payload.get("roles", []),
                "permissions": payload.get("permissions", []),
                "auth_method": "jwt",
            }

        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid token")

    async def validate_api_key(self, api_key: str) -> Dict[str, Any]:
        """Validate API key against secure storage."""
        import hmac

        # Load valid API keys from environment or Azure Key Vault
        # Format: API_KEY_<name>=<key>:<user_id>:<roles>
        # Check against environment-configured API keys
        for env_key, env_value in os.environ.items():
            if env_key.startswith("API_KEY_"):
                try:
                    key_parts = env_value.split(":", 2)
                    if len(key_parts) == 3:
                        stored_key, user_id, roles_str = key_parts
                        # Use constant-time comparison to prevent timing attacks
                        if hmac.compare_digest(stored_key, api_key):
                            roles = [r.strip() for r in roles_str.split(",")]
                            return {
                                "user_id": user_id,
                                "roles": roles,
                                "auth_method": "api_key",
                            }
                except Exception as e:
                    logger.error(f"Error parsing API key config {env_key}: {e}")
                    continue

        # If Azure Key Vault is configured, check there
        if hasattr(self, "app") and hasattr(self.app.state, "azure_services"):
            try:
                azure_services = self.app.state.azure_services
                if azure_services and azure_services._keyvault_client:
                    # Attempt to validate against Key Vault
                    # This is a simplified version - implement proper key validation
                    pass
            except Exception as e:
                logger.error(f"Error checking Key Vault: {e}")

        raise HTTPException(status_code=401, detail="Invalid API key")

    async def validate_service_key(self, service_key: str) -> Dict[str, Any]:
        """Validate service account key"""
        import hmac

        # Validate against Azure Key Vault or similar
        service_keys_env = os.getenv("SERVICE_KEYS", "")
        if not service_keys_env:
            raise HTTPException(status_code=401, detail="Invalid service key")

        valid_service_keys = [
            k.strip() for k in service_keys_env.split(",") if k.strip()
        ]

        # Use constant-time comparison to prevent timing attacks
        is_valid = any(
            hmac.compare_digest(service_key, valid_key)
            for valid_key in valid_service_keys
        )

        if not is_valid:
            raise HTTPException(status_code=401, detail="Invalid service key")

        return {
            "user_id": "service_account",
            "roles": ["service", "admin"],
            "auth_method": "service_key",
        }

    def get_auth_scope(self, user_info: Dict[str, Any]) -> str:
        """Determine authorization scope based on roles"""
        roles = user_info.get("roles", [])

        if "admin" in roles:
            return "admin"
        elif "manager" in roles:
            return "manager"
        elif "analyst" in roles:
            return "analyst"
        elif "viewer" in roles:
            return "viewer"
        else:
            return "limited"

    @staticmethod
    def get_current_user(request: Request) -> Dict[str, Any]:
        """Get current authenticated user from request state"""
        return getattr(request.state, "user", None)
