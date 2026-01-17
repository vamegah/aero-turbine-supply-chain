import sys
import json

sys.path.insert(0, ".")
from src.services.monitoring_service import MetricsCollector

c = MetricsCollector()
print(json.dumps(sorted([m.name for m in c.registry.collect()])))
