# src/services/__init__.py
"""Services package for AeroTurbine Solutions supply chain system."""

"""Services package for AeroTurbine Solutions supply chain system.

Avoid importing heavyweight submodules at package import time — tests
import submodules directly (e.g., `src.services.azure_services`) and
importing them should not force the entire `services` package to load
components that pull in large third-party SDKs during test collection.
"""

__all__ = []
