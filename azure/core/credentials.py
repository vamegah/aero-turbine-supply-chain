"""Minimal credentials shim exposing TokenCredential for tests."""


class TokenCredential:
    """Lightweight stand-in for Azure TokenCredential base class."""

    def get_token(self, *scopes):
        raise NotImplementedError()


class DefaultAzureCredential(TokenCredential):
    """Simple no-op credential used in test environments."""

    def get_token(self, *scopes):
        return None


__all__ = ["TokenCredential", "DefaultAzureCredential"]
