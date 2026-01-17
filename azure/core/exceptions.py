"""Minimal exceptions shim exposing AzureError and common subclasses used in tests."""


class AzureError(Exception):
    """Base Azure error for compatibility with tests."""


class ClientAuthenticationError(AzureError):
    """Raised when client authentication to Azure fails."""


__all__ = ["AzureError", "ClientAuthenticationError"]
