import importlib
import azure

print("azure module:", azure)
print("has cosmos:", hasattr(azure, "cosmos"))
try:
    m = importlib.import_module("azure.cosmos")
    print("imported azure.cosmos ->", m)
    setattr(azure, "cosmos", m)
    print("has cosmos after set:", hasattr(azure, "cosmos"))
except Exception as e:
    print("import azure.cosmos failed:", e)

try:
    m = importlib.import_module("azure.monitor.opentelemetry.exporter")
    print("imported monitor exporter ->", m)
    import azure as _a

    setattr(_a, "monitor", importlib.import_module("azure.monitor"))
    print("has monitor after set:", hasattr(_a, "monitor"))
except Exception as e:
    print("import azure.monitor failed:", e)

try:
    m = importlib.import_module("azure.ai.formrecognizer")
    print("imported formrecognizer ->", m)
except Exception as e:
    print("import azure.ai.formrecognizer failed:", e)
