from prometheus_client import CollectorRegistry, Counter

r = CollectorRegistry()
Counter("http_requests_total", "desc", ["m"], registry=r)
print(sorted(set(m.name for m in r.collect())))
