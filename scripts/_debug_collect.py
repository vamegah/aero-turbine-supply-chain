from prometheus_client.core import CounterMetricFamily, GaugeMetricFamily
from prometheus_client import CollectorRegistry


class C:
    def __init__(self, n):
        self.n = n

    def collect(self):
        return [CounterMetricFamily(self.n, "doc")]


r = CollectorRegistry()
r.register(C("http_requests_total"))
g = GaugeMetricFamily("http_requests_total", "doc")


def _collect_gauge():
    return [g]


class G:
    def collect(self):
        return [g]


r.register(G())
print([m.name for m in r.collect()])
