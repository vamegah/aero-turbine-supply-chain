"""
Logging Plugin for Semantic Kernel.
Provides audit logging and monitoring capabilities.
"""

import hashlib
import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function



class LogLevel(str, Enum):
    """Log levels for audit logging."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class LogCategory(str, Enum):
    """Categories for audit logs."""

    AGENT = "agent"
    WORKFLOW = "workflow"
    INVENTORY = "inventory"
    SUPPLIER = "supplier"
    PURCHASE_ORDER = "purchase_order"
    SYSTEM = "system"
    SECURITY = "security"
    PERFORMANCE = "performance"


@dataclass
class AuditLogEntry:
    """Audit log entry structure."""

    timestamp: datetime
    level: LogLevel
    category: LogCategory
    component: str
    action: str
    user_id: str
    session_id: str
    details: Dict[str, Any]
    correlation_id: str
    duration_ms: Optional[int] = None
    success: Optional[bool] = None
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        result = asdict(self)
        result["timestamp"] = self.timestamp.isoformat()
        return result

    def calculate_hash(self) -> str:
        """Calculate hash for log entry integrity."""
        data_str = json.dumps(self.to_dict(), sort_keys=True)
        return hashlib.sha256(data_str.encode()).hexdigest()


class LoggingPlugin:
    """
    Plugin for audit logging and monitoring.
    Provides centralized logging for all agent activities.
    """

    def __init__(self, kernel: Kernel = None):
        """Initialize Logging Plugin."""
        self.kernel = kernel
        self.logger = logging.getLogger(__name__)

        # In-memory log store (in production, use persistent storage)
        self._audit_logs: List[AuditLogEntry] = []
        self._performance_metrics: Dict[str, List[Dict[str, Any]]] = {}

        # Configuration
        self._config = {
            "retention_days": 90,
            "max_logs_in_memory": 10000,
            "log_to_file": True,
            "log_file_path": "logs/audit.log",
            "max_detail_bytes": 4096,
        }

    @kernel_function(
        name="log_audit_event", description="Log an audit event with structured data"
    )
    async def log_audit_event(
        self,
        level: LogLevel,
        category: LogCategory,
        component: str,
        action: str,
        user_id: str = "system",
        details: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        duration_ms: Optional[int] = None,
        success: Optional[bool] = None,
        error_message: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Log an audit event.

        Args:
            level: Log level
            category: Log category
            component: Component/agent name
            action: Action performed
            user_id: User/agent ID
            details: Additional details
            correlation_id: Correlation ID for tracing
            duration_ms: Duration in milliseconds
            success: Whether action was successful
            error_message: Error message if any

        Returns:
            Log entry confirmation
        """
        # Generate correlation ID if not provided
        if not correlation_id:
            correlation_id = self._generate_correlation_id()

        # Create session ID
        session_id = (
            f"SESS_{hashlib.md5(correlation_id.encode()).hexdigest()[:8].upper()}"
        )

        # Sanitize details
        details = self._sanitize_log_details(details or {})

        # Create log entry
        log_entry = AuditLogEntry(
            timestamp=datetime.now(timezone.utc),
            level=level,
            category=category,
            component=component,
            action=action,
            user_id=user_id,
            session_id=session_id,
            details=details,
            correlation_id=correlation_id,
            duration_ms=duration_ms,
            success=success,
            error_message=error_message,
        )

        # Store log entry
        self._audit_logs.append(log_entry)

        # Clean up old logs if needed
        if len(self._audit_logs) > self._config["max_logs_in_memory"]:
            self._cleanup_old_logs()

        # Also log to standard logging
        log_message = f"[{correlation_id}] {component}.{action} - {level.value}"
        if error_message:
            log_message += f" - ERROR: {error_message}"

        details_summary = self._summarize_data(details) if details else {}
        if level == LogLevel.ERROR or level == LogLevel.CRITICAL:
            self.logger.error(log_message, extra={"details": details_summary})
        elif level == LogLevel.WARNING:
            self.logger.warning(log_message, extra={"details": details_summary})
        else:
            self.logger.info(log_message, extra={"details": details_summary})

        # Log to file if configured
        if self._config["log_to_file"]:
            await self._write_to_log_file(log_entry)

        return {
            "status": "logged",
            "log_entry_id": log_entry.calculate_hash(),
            "correlation_id": correlation_id,
            "session_id": session_id,
            "timestamp": log_entry.timestamp.isoformat(),
        }

    def _generate_correlation_id(self) -> str:
        """Generate a unique correlation ID."""
        import random
        import string

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        random_str = "".join(
            random.choices(string.ascii_uppercase + string.digits, k=6)
        )
        return f"CORR_{timestamp}_{random_str}"

    def _cleanup_old_logs(self) -> None:
        """Clean up logs older than retention period."""
        cutoff_date = datetime.now(timezone.utc) - timedelta(
            days=self._config["retention_days"]
        )
        self._audit_logs = [
            log for log in self._audit_logs if log.timestamp > cutoff_date
        ]

    async def _write_to_log_file(self, log_entry: AuditLogEntry) -> None:
        """Write log entry to file (simplified)."""
        try:
            import os

            os.makedirs("logs", exist_ok=True)

            log_data = log_entry.to_dict()
            log_line = json.dumps(log_data) + "\n"

            with open(self._config["log_file_path"], "a", encoding="utf-8") as f:
                f.write(log_line)
        except Exception as e:
            self.logger.error(f"Failed to write to log file: {e}")

    @kernel_function(
        name="log_agent_activity",
        description="Log agent activity with standardized format",
    )
    async def log_agent_activity(
        self,
        agent_name: str,
        action: str,
        input_data: Optional[Dict[str, Any]] = None,
        output_data: Optional[Dict[str, Any]] = None,
        duration_ms: Optional[int] = None,
        success: bool = True,
        error_message: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Log agent activity.

        Args:
            agent_name: Name of the agent
            action: Action performed by agent
            input_data: Input data to the agent
            output_data: Output data from the agent
            duration_ms: Duration in milliseconds
            success: Whether action was successful
            error_message: Error message if any

        Returns:
            Log entry confirmation
        """
        # Prepare details
        details = {
            "agent": agent_name,
            "action": action,
            "input_summary": self._summarize_data(input_data) if input_data else None,
            "output_summary": (
                self._summarize_data(output_data) if output_data else None
            ),
            "input_size": len(json.dumps(input_data or {})) if input_data else 0,
            "output_size": len(json.dumps(output_data or {})) if output_data else 0,
        }

        # Determine log level
        if not success:
            level = LogLevel.ERROR
        elif duration_ms and duration_ms > 5000:  # Slow operation
            level = LogLevel.WARNING
        else:
            level = LogLevel.INFO

        # Log the event
        return await self.log_audit_event(
            level=level,
            category=LogCategory.AGENT,
            component=f"agent.{agent_name}",
            action=action,
            user_id=f"agent:{agent_name}",
            details=details,
            duration_ms=duration_ms,
            success=success,
            error_message=error_message,
        )

    def _summarize_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a summary of data for logging."""
        if not data:
            return {}

        summary = {}
        for key, value in data.items():
            if isinstance(value, (str, int, float, bool)):
                summary[key] = value
            elif isinstance(value, dict):
                summary[key] = f"dict({len(value)} items)"
            elif isinstance(value, list):
                summary[key] = f"list({len(value)} items)"
            elif hasattr(value, "__len__"):
                summary[key] = f"{type(value).__name__}({len(value)} items)"
            else:
                summary[key] = str(type(value).__name__)

        return summary

    @kernel_function(
        name="log_workflow_step", description="Log a workflow step execution"
    )
    async def log_workflow_step(
        self,
        workflow_name: str,
        step_name: str,
        step_number: int,
        total_steps: int,
        input_data: Optional[Dict[str, Any]] = None,
        output_data: Optional[Dict[str, Any]] = None,
        duration_ms: Optional[int] = None,
        success: bool = True,
    ) -> Dict[str, Any]:
        """
                Log a workflow step execution.

                Args:
                    workflow_name: Name of the workflow
                    step_name: Name of the step
                    step_number: Step number in sequence
                    total_steps: Total number of steps
                    input_data: Input data to the step
                    output_data: Output data from the step
                    duration_ms: Duration in milliseconds
                    success: Whether step was successful

                Returns:
        :           Log entry confirmation
        """
        # Prepare details
        details = {
            "workflow": workflow_name,
            "step": step_name,
            "step_number": step_number,
            "total_steps": total_steps,
            "progress_percentage": (
                (step_number / total_steps * 100) if total_steps > 0 else 0
            ),
            "input_summary": self._summarize_data(input_data) if input_data else None,
            "output_summary": (
                self._summarize_data(output_data) if output_data else None
            ),
        }

        # Determine log level
        if not success:
            level = LogLevel.ERROR
        else:
            level = LogLevel.INFO

        # Log the event
        return await self.log_audit_event(
            level=level,
            category=LogCategory.WORKFLOW,
            component=f"workflow.{workflow_name}",
            action=f"step.{step_name}",
            user_id="workflow_engine",
            details=details,
            duration_ms=duration_ms,
            success=success,
        )

    @kernel_function(
        name="query_audit_logs", description="Query audit logs with filters"
    )
    async def query_audit_logs(
        self,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        level: Optional[LogLevel] = None,
        category: Optional[LogCategory] = None,
        component: Optional[str] = None,
        action: Optional[str] = None,
        user_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """
        Query audit logs with filters.

        Args:
            start_time: Start time filter (ISO format)
            end_time: End time filter (ISO format)
            level: Log level filter
            category: Log category filter
            component: Component filter
            action: Action filter
            user_id: User ID filter
            correlation_id: Correlation ID filter
            limit: Maximum number of results
            offset: Offset for pagination

        Returns:
            Filtered audit logs
        """
        self.logger.info("Querying audit logs with filters")

        # Parse time filters (UTC-aware)
        start_dt = (
            self._parse_iso_datetime(start_time)
            if start_time
            else datetime.min.replace(tzinfo=timezone.utc)
        )
        end_dt = (
            self._parse_iso_datetime(end_time)
            if end_time
            else datetime.max.replace(tzinfo=timezone.utc)
        )

        # Filter logs
        filtered_logs = []
        for log in self._audit_logs:
            if not (start_dt <= log.timestamp <= end_dt):
                continue

            if level and log.level != level:
                continue

            if category and log.category != category:
                continue

            if component and log.component != component:
                continue

            if action and log.action != action:
                continue

            if user_id and log.user_id != user_id:
                continue

            if correlation_id and log.correlation_id != correlation_id:
                continue

            filtered_logs.append(log)

        # Sort by timestamp (newest first)
        filtered_logs.sort(key=lambda x: x.timestamp, reverse=True)

        # Apply pagination
        total_count = len(filtered_logs)
        paginated_logs = filtered_logs[offset : offset + limit]

        # Calculate statistics
        stats = self._calculate_log_statistics(paginated_logs)

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "query": {
                "start_time": start_time,
                "end_time": end_time,
                "filters": {
                    "level": level.value if level else None,
                    "category": category.value if category else None,
                    "component": component,
                    "action": action,
                    "user_id": user_id,
                    "correlation_id": correlation_id,
                },
                "pagination": {
                    "limit": limit,
                    "offset": offset,
                    "total_count": total_count,
                },
            },
            "results": {
                "total_matching": total_count,
                "returned": len(paginated_logs),
                "logs": [log.to_dict() for log in paginated_logs],
            },
            "statistics": stats,
        }

    def _calculate_log_statistics(self, logs: List[AuditLogEntry]) -> Dict[str, Any]:
        """Calculate statistics from logs."""
        if not logs:
            return {}

        # Level distribution
        level_dist = {}
        for log in logs:
            level_dist[log.level.value] = level_dist.get(log.level.value, 0) + 1

        # Category distribution
        category_dist = {}
        for log in logs:
            category_dist[log.category.value] = (
                category_dist.get(log.category.value, 0) + 1
            )

        # Success rate
        success_logs = [log for log in logs if log.success]
        success_rate = (len(success_logs) / len(logs) * 100) if logs else 0

        # Average duration
        durations = [log.duration_ms for log in logs if log.duration_ms]
        avg_duration = sum(durations) / len(durations) if durations else 0

        # Most active components
        component_activity = {}
        for log in logs:
            component_activity[log.component] = (
                component_activity.get(log.component, 0) + 1
            )

        top_components = sorted(
            component_activity.items(), key=lambda x: x[1], reverse=True
        )[:5]

        return {
            "level_distribution": level_dist,
            "category_distribution": category_dist,
            "success_rate": success_rate,
            "average_duration_ms": avg_duration,
            "top_components": top_components,
            "time_range": (
                {
                    "start": min(log.timestamp for log in logs).isoformat(),
                    "end": max(log.timestamp for log in logs).isoformat(),
                }
                if logs
                else {}
            ),
        }

    @kernel_function(
        name="log_performance_metric",
        description="Log performance metrics for monitoring",
    )
    async def log_performance_metric(
        self,
        metric_name: str,
        value: float,
        unit: str = "ms",
        tags: Optional[Dict[str, str]] = None,
        timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Log performance metrics.

        Args:
            metric_name: Name of the metric
            value: Metric value
            unit: Unit of measurement
            tags: Additional tags
            timestamp: Optional timestamp (ISO format)

        Returns:
            Log confirmation
        """
        metric_timestamp = (
            self._parse_iso_datetime(timestamp)
            if timestamp
            else datetime.now(timezone.utc)
        )

        metric_entry = {
            "timestamp": metric_timestamp.isoformat(),
            "metric": metric_name,
            "value": value,
            "unit": unit,
            "tags": tags or {},
        }

        # Store metric
        if metric_name not in self._performance_metrics:
            self._performance_metrics[metric_name] = []

        self._performance_metrics[metric_name].append(metric_entry)

        # Keep only last 1000 entries per metric
        if len(self._performance_metrics[metric_name]) > 1000:
            self._performance_metrics[metric_name] = self._performance_metrics[
                metric_name
            ][-1000:]

        # Also log as audit event
        await self.log_audit_event(
            level=LogLevel.INFO,
            category=LogCategory.PERFORMANCE,
            component="performance_monitor",
            action="metric_recorded",
            user_id="system",
            details=metric_entry,
        )

        return {
            "status": "logged",
            "metric": metric_name,
            "value": value,
            "unit": unit,
            "timestamp": metric_timestamp.isoformat(),
        }

    @kernel_function(
        name="get_performance_report", description="Get performance metrics report"
    )
    async def get_performance_report(
        self,
        metric_names: Optional[List[str]] = None,
        time_range_hours: int = 24,
        aggregation: str = "hourly",
    ) -> Dict[str, Any]:
        """
        Get performance metrics report.

        Args:
            metric_names: List of metric names to include
            time_range_hours: Time range in hours
            aggregation: Aggregation level (hourly, daily, raw)

        Returns:
            Performance report
        """
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=time_range_hours)

        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "time_range_hours": time_range_hours,
            "aggregation": aggregation,
            "metrics": {},
        }

        metrics_to_report = metric_names or list(self._performance_metrics.keys())

        for metric_name in metrics_to_report:
            if metric_name not in self._performance_metrics:
                continue

            # Filter by time range
            metric_data = [
                m
                for m in self._performance_metrics[metric_name]
                if self._parse_iso_datetime(m["timestamp"]) >= cutoff_time
            ]

            if not metric_data:
                continue

            # Calculate statistics
            values = [m["value"] for m in metric_data]

            report["metrics"][metric_name] = {
                "count": len(metric_data),
                "min": min(values),
                "max": max(values),
                "average": sum(values) / len(values),
                "latest": metric_data[-1]["value"],
                "unit": metric_data[0]["unit"] if metric_data else "unknown",
                "trend": self._calculate_trend(values),
                "raw_data": metric_data if aggregation == "raw" else None,
            }

            # Add aggregated data
            if aggregation != "raw":
                report["metrics"][metric_name]["aggregated"] = self._aggregate_metrics(
                    metric_data, aggregation
                )

        return report

    def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend direction."""
        if len(values) < 2:
            return "stable"

        recent = values[-5:] if len(values) >= 5 else values
        older = values[-10:-5] if len(values) >= 10 else values[: len(values) // 2]

        if not older:
            return "stable"

        avg_recent = sum(recent) / len(recent)
        avg_older = sum(older) / len(older)

        if avg_recent > avg_older * 1.1:
            return "increasing"
        elif avg_recent < avg_older * 0.9:
            return "decreasing"
        else:
            return "stable"

    def _aggregate_metrics(
        self, metric_data: List[Dict[str, Any]], aggregation: str
    ) -> List[Dict[str, Any]]:
        """Aggregate metrics by time period."""
        if not metric_data:
            return []

        # Group by time period
        aggregated = {}

        for entry in metric_data:
            timestamp = self._parse_iso_datetime(entry["timestamp"])

            if aggregation == "hourly":
                key = timestamp.replace(minute=0, second=0, microsecond=0)
            elif aggregation == "daily":
                key = timestamp.replace(hour=0, minute=0, second=0, microsecond=0)
            else:
                continue

            key_str = key.isoformat()

            if key_str not in aggregated:
                aggregated[key_str] = {"timestamp": key_str, "values": [], "count": 0}

            aggregated[key_str]["values"].append(entry["value"])
            aggregated[key_str]["count"] += 1

        # Calculate averages
        result = []
        for key, data in aggregated.items():
            result.append(
                {
                    "timestamp": key,
                    "average": sum(data["values"]) / len(data["values"]),
                    "min": min(data["values"]),
                    "max": max(data["values"]),
                    "count": data["count"],
                }
            )

        # Sort by timestamp
        result.sort(key=lambda x: x["timestamp"])

        return result

    @kernel_function(
        name="generate_audit_report", description="Generate audit report for compliance"
    )
    async def generate_audit_report(
        self, start_date: str, end_date: str, report_type: str = "compliance"
    ) -> Dict[str, Any]:
        """
        Generate audit report for compliance.

        Args:
            start_date: Start date (ISO format)
            end_date: End date (ISO format)
            report_type: Type of report

        Returns:
            Audit report
        """
        self.logger.info(
            f"Generating {report_type} audit report from {start_date} to {end_date}"
        )

        # Query logs for the period
        logs_result = await self.query_audit_logs(
            start_time=start_date,
            end_time=end_date,
            limit=10000,  # Large limit for report generation
        )

        logs = logs_result.get("results", {}).get("logs", [])

        # Generate report based on type
        if report_type == "compliance":
            report = self._generate_compliance_report(logs, start_date, end_date)
        elif report_type == "security":
            report = self._generate_security_report(logs, start_date, end_date)
        elif report_type == "performance":
            report = self._generate_performance_report(logs, start_date, end_date)
        else:
            report = self._generate_summary_report(logs, start_date, end_date)

        # Add metadata
        report["metadata"] = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "report_type": report_type,
            "period": {"start": start_date, "end": end_date},
            "total_logs_analyzed": len(logs),
        }

        return report

    def _generate_compliance_report(
        self, logs: List[Dict[str, Any]], start_date: str, end_date: str
    ) -> Dict[str, Any]:
        """Generate compliance audit report."""
        # Group by category and action
        activity_summary = {}
        for log in logs:
            category = log["category"]
            action = log["action"]

            key = f"{category}.{action}"
            if key not in activity_summary:
                activity_summary[key] = {
                    "category": category,
                    "action": action,
                    "total": 0,
                    "successful": 0,
                    "failed": 0,
                    "avg_duration_ms": 0,
                    "durations": [],
                }

            summary = activity_summary[key]
            summary["total"] += 1

            if log.get("success"):
                summary["successful"] += 1
            else:
                summary["failed"] += 1

            if log.get("duration_ms"):
                summary["durations"].append(log["duration_ms"])

        # Calculate averages
        for summary in activity_summary.values():
            if summary["durations"]:
                summary["avg_duration_ms"] = sum(summary["durations"]) / len(
                    summary["durations"]
                )
            summary.pop("durations", None)

        # Identify compliance issues
        compliance_issues = []
        for log in logs:
            if log["level"] in ["error", "critical"] and log["category"] in [
                "security",
                "system",
            ]:
                issue = {
                    "timestamp": log["timestamp"],
                    "level": log["level"],
                    "component": log["component"],
                    "action": log["action"],
                    "details": log.get("details", {}),
                    "error_message": log.get("error_message"),
                }
                compliance_issues.append(issue)

        return {
            "activity_summary": list(activity_summary.values()),
            "compliance_issues": compliance_issues,
            "success_rate_overall": (
                (
                    sum(s["successful"] for s in activity_summary.values())
                    / sum(s["total"] for s in activity_summary.values())
                    * 100
                )
                if activity_summary
                else 0
            ),
            "recommendations": [
                "Review failed actions for compliance gaps",
                "Update access controls based on activity patterns",
                "Document all system changes in change log",
            ],
        }

    def _generate_security_report(
        self, logs: List[Dict[str, Any]], start_date: str, end_date: str
    ) -> Dict[str, Any]:
        """Generate security audit report."""
        security_logs = [log for log in logs if log["category"] == "security"]

        # Analyze access patterns
        access_patterns = {}
        for log in security_logs:
            user = log["user_id"]
            if user not in access_patterns:
                access_patterns[user] = {
                    "user_id": user,
                    "access_count": 0,
                    "last_access": log["timestamp"],
                    "actions": set(),
                    "components": set(),
                }

            pattern = access_patterns[user]
            pattern["access_count"] += 1
            pattern["last_access"] = max(pattern["last_access"], log["timestamp"])
            pattern["actions"].add(log["action"])
            pattern["components"].add(log["component"])

        # Convert sets to lists for serialization
        for pattern in access_patterns.values():
            pattern["actions"] = list(pattern["actions"])
            pattern["components"] = list(pattern["components"])

        # Identify suspicious activities
        suspicious_activities = []
        for log in security_logs:
            if log["level"] in ["error", "critical"]:
                suspicious_activities.append(
                    {
                        "timestamp": log["timestamp"],
                        "user_id": log["user_id"],
                        "component": log["component"],
                        "action": log["action"],
                        "details": log.get("details", {}),
                        "error_message": log.get("error_message"),
                    }
                )

        return {
            "access_patterns": list(access_patterns.values()),
            "suspicious_activities": suspicious_activities,
            "total_security_events": len(security_logs),
            "security_recommendations": [
                "Review access patterns for anomalies",
                "Implement multi-factor authentication for sensitive operations",
                "Regularly review and update access permissions",
            ],
        }

    def _generate_performance_report(
        self, logs: List[Dict[str, Any]], start_date: str, end_date: str
    ) -> Dict[str, Any]:
        """Generate performance audit report."""
        performance_logs = [log for log in logs if log["category"] == "performance"]

        # Analyze response times
        response_times = []
        for log in performance_logs:
            if log.get("duration_ms"):
                response_times.append(
                    {
                        "timestamp": log["timestamp"],
                        "component": log["component"],
                        "action": log["action"],
                        "duration_ms": log["duration_ms"],
                    }
                )

        # Calculate statistics
        durations = [rt["duration_ms"] for rt in response_times]

        if durations:
            avg_duration = sum(durations) / len(durations)
            p95_duration = sorted(durations)[int(len(durations) * 0.95)]
            p99_duration = sorted(durations)[int(len(durations) * 0.99)]
        else:
            avg_duration = p95_duration = p99_duration = 0

        # Identify slow components
        component_performance = {}
        for rt in response_times:
            component = rt["component"]
            if component not in component_performance:
                component_performance[component] = {
                    "component": component,
                    "count": 0,
                    "total_duration": 0,
                    "durations": [],
                }

            perf = component_performance[component]
            perf["count"] += 1
            perf["total_duration"] += rt["duration_ms"]
            perf["durations"].append(rt["duration_ms"])

        # Calculate averages and percentiles
        for perf in component_performance.values():
            perf["avg_duration"] = perf["total_duration"] / perf["count"]
            perf["p95_duration"] = sorted(perf["durations"])[
                int(len(perf["durations"]) * 0.95)
            ]
            perf.pop("durations", None)

        # Sort by average duration (slowest first)
        component_performance_list = sorted(
            component_performance.values(),
            key=lambda x: x["avg_duration"],
            reverse=True,
        )

        return {
            "response_time_statistics": {
                "average_ms": avg_duration,
                "p95_ms": p95_duration,
                "p99_ms": p99_duration,
                "total_measurements": len(durations),
            },
            "component_performance": component_performance_list[:10],  # Top 10 slowest
            "performance_recommendations": [
                "Optimize slowest components identified in report",
                "Implement caching for frequent operations",
                "Review database query performance",
            ],
        }

    def _generate_summary_report(
        self, logs: List[Dict[str, Any]], start_date: str, end_date: str
    ) -> Dict[str, Any]:
        """Generate summary audit report."""
        # Basic statistics
        total_logs = len(logs)

        level_dist = {}
        category_dist = {}
        component_dist = {}

        for log in logs:
            level_dist[log["level"]] = level_dist.get(log["level"], 0) + 1
            category_dist[log["category"]] = category_dist.get(log["category"], 0) + 1
            component_dist[log["component"]] = (
                component_dist.get(log["component"], 0) + 1
            )

        # Success rate
        success_logs = [log for log in logs if log.get("success")]
        success_rate = (len(success_logs) / total_logs * 100) if total_logs > 0 else 0

        # Top activities
        top_activities = sorted(
            [(component, count) for component, count in component_dist.items()],
            key=lambda x: x[1],
            reverse=True,
        )[:10]

        return {
            "summary_statistics": {
                "total_logs": total_logs,
                "success_rate": success_rate,
                "level_distribution": level_dist,
                "category_distribution": category_dist,
            },
            "top_activities": top_activities,
            "period_analysis": {
                "logs_per_day": total_logs
                / (
                    (
                        self._parse_iso_datetime(end_date)
                        - self._parse_iso_datetime(start_date)
                    ).days
                    or 1
                ),
                "busiest_hour": self._find_busiest_hour(logs),
            },
        }

    def _find_busiest_hour(self, logs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Find the busiest hour based on log volume."""
        hourly_counts = {}

        for log in logs:
            timestamp = self._parse_iso_datetime(log["timestamp"])
            hour_key = timestamp.replace(minute=0, second=0, microsecond=0)
            hourly_counts[hour_key] = hourly_counts.get(hour_key, 0) + 1

        if not hourly_counts:
            return {}

        busiest_hour = max(hourly_counts.items(), key=lambda x: x[1])

        return {"hour": busiest_hour[0].isoformat(), "log_count": busiest_hour[1]}

    def _parse_iso_datetime(self, dt_str: Optional[str]) -> datetime:
        """Parse ISO datetime string and return UTC-aware datetime."""
        if not dt_str:
            return datetime.now(timezone.utc)
        try:
            dt = datetime.fromisoformat(dt_str)
        except Exception:
            return datetime.now(timezone.utc)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    def _sanitize_log_details(self, details: Dict[str, Any]) -> Dict[str, Any]:
        """Redact sensitive fields and limit payload size in details."""
        max_bytes = self._config.get("max_detail_bytes", 4096)
        sensitive_tokens = [
            "password",
            "secret",
            "token",
            "key",
            "authorization",
            "apikey",
            "api_key",
            "access_token",
            "refresh_token",
            "connection_string",
        ]

        def redact(obj: Any) -> Any:
            if isinstance(obj, dict):
                result: Dict[str, Any] = {}
                for k, v in obj.items():
                    kl = str(k).lower()
                    if any(s in kl for s in sensitive_tokens):
                        result[k] = "[REDACTED]"
                    else:
                        result[k] = redact(v)
                return result
            if isinstance(obj, list):
                limited = obj[:20]
                return [redact(v) for v in limited]
            if isinstance(obj, tuple):
                limited = obj[:20]
                return [redact(v) for v in limited]
            if isinstance(obj, (str, bytes)):
                s = obj if isinstance(obj, str) else obj.decode(errors="ignore")
                encoded = s.encode("utf-8")
                if len(encoded) > max_bytes:
                    return (
                        encoded[:max_bytes].decode(errors="ignore") + "... [TRUNCATED]"
                    )
                return s
            return obj

        return redact(details)
