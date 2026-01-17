import pytest
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram
from src.services.monitoring_service import MetricsCollector


def test_setup_metrics_initializes_prometheus_metrics():
    collector = MetricsCollector()
    # Check that metrics are instances of Prometheus types
    assert isinstance(collector.request_count, Counter)
    assert isinstance(collector.request_duration, Histogram)
    assert isinstance(collector.agent_executions, Counter)
    assert isinstance(collector.agent_duration, Histogram)
    assert isinstance(collector.active_connections, Gauge)
    assert isinstance(collector.memory_usage, Gauge)


def test_metrics_registered_in_registry():
    collector = MetricsCollector()
    metric_names = set(m.name for m in collector.registry.collect())
    expected_names = {
        "http_requests_total",
        "http_request_duration_seconds",
        "agent_executions_total",
        "agent_execution_duration_seconds",
        "active_connections",
        "memory_usage_bytes",
    }
    assert expected_names.issubset(metric_names)
