# Lightweight local `azure` package shim used in tests to allow
# patching `azure.cosmos`, `azure.monitor`, `azure.ai.formrecognizer`, etc.
# This package is intentionally minimal and only creates placeholder
# submodules so `unittest.mock.patch('azure.cosmos')` and similar
# will succeed during test runs.

import sys
import types
import importlib
import os

# Try to import a real upstream `azure` package from site-packages (if
# installed). We temporarily remove the repository root from `sys.path`
# and remove the current `azure` entry from `sys.modules` to avoid
# recursively importing this shim.
_real_azure = None
_repo_root = os.getcwd()
_p0 = None
try:
    if sys.path:
        _p0 = sys.path[0]
        if _p0 in ("", _repo_root):
            sys.path.pop(0)
    _backup = sys.modules.pop("azure", None)
    try:
        _real_azure = importlib.import_module("azure")
    except Exception:
        _real_azure = None
    finally:
        if _backup is not None:
            sys.modules["azure"] = _backup
        if _p0 is not None and (_p0 in ("", _repo_root) is False):
            # leave as-is
            pass
        else:
            # restore original first entry if we removed it
            if _p0 is not None:
                sys.path.insert(0, _p0)
except Exception:
    # Best-effort: if anything unexpected happens while probing the
    # real site-packages `azure` package, ignore and continue with the
    # local shim so tests can run without the full Azure SDK.
    _real_azure = None

_subs = [
    "cosmos",
    "monitor",
    "monitor.opentelemetry",
    "monitor.opentelemetry.exporter",
    "ai",
    "ai.formrecognizer",
    "storage",
    "storage.blob",
    "keyvault",
    "keyvault.secrets",
]

# Ensure `azure` module entry exists (this file is the azure package)
this_mod = sys.modules.setdefault(__name__, types.ModuleType(__name__))

for name in _subs:
    fullname = f"azure.{name}"
    if fullname not in sys.modules:
        # If the real azure package provides this submodule, prefer it.
        if _real_azure is not None:
            try:
                real_mod = getattr(_real_azure, name.split(".")[0], None)
                if real_mod is not None:
                    # register upstream submodule
                    sys.modules[fullname] = real_mod
                    continue
            except Exception:
                pass

        mod = types.ModuleType(fullname)
        sys.modules[fullname] = mod

    # Attach the top-level attribute (e.g., azure.cosmos) if missing
    top_attr = name.split(".")[0]
    if not hasattr(this_mod, top_attr):
        setattr(this_mod, top_attr, sys.modules[f"azure.{top_attr}"])

# Provide a helpful repr
__all__ = [s.split(".")[0] for s in _subs]
__all__ = sorted(set(__all__))


def __repr__():
    return f"<local azure shim; submodules: {', '.join(__all__)}>"


# Populate well-known client/class names expected by tests so that
# `unittest.mock.patch('azure.cosmos.CosmosClient')` and similar calls
# succeed even when the real Azure SDK is not installed.
try:
    if "azure.cosmos" in sys.modules:
        setattr(
            sys.modules["azure.cosmos"], "CosmosClient", type("CosmosClient", (), {})
        )
    if "azure.storage.blob" in sys.modules:
        setattr(
            sys.modules["azure.storage.blob"],
            "BlobServiceClient",
            type("BlobServiceClient", (), {}),
        )
    if "azure.ai.formrecognizer" in sys.modules:
        setattr(
            sys.modules["azure.ai.formrecognizer"],
            "DocumentAnalysisClient",
            type("DocumentAnalysisClient", (), {}),
        )
    if "azure.monitor.opentelemetry.exporter" in sys.modules:
        setattr(
            sys.modules["azure.monitor.opentelemetry.exporter"],
            "AzureMonitorTraceExporter",
            type("AzureMonitorTraceExporter", (), {}),
        )
except Exception:
    pass
