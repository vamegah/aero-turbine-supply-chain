"""Minimal azure.core shim for tests.

This package provides tiny compatibility shims so imports like
`from azure.core.credentials import TokenCredential` and
`from azure.core.exceptions import AzureError` succeed during tests
when the real Azure SDK isn't available in the environment.
"""

from . import credentials  # re-export for convenience
from . import exceptions

__all__ = ["credentials", "exceptions"]
