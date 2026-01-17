#!/usr/bin/env python3
"""
Performance Monitoring Script for AeroTurbine Solutions
Monitors agent performance, LLM usage, and system metrics
"""

import argparse
import asyncio
import json
import os
import statistics
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List

import matplotlib.pyplot as plt
import seaborn as sns
from azure.identity import DefaultAzureCredential
from azure.monitor.query import LogsQueryClient, MetricsQueryClient

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.data_models.schemas import AgentMetrics, WorkflowMetrics
from src.services.monitoring_service import MonitoringService


@dataclass
class PerformanceMetrics:
    """Performance metrics collection"""

    timestamp: datetime
    agent_metrics: Dict[str, AgentMetrics]
    workflow_metrics: Dict[str, WorkflowMetrics]
    system_metrics: Dict[str, float]
    llm_metrics: Dict[str, Any]


class PerformanceMonitor:
    def __init__(self, config_file: str = "config/monitoring_config.yaml"):
        self.config = self._load_config(config_file)
        self.monitoring_service = MonitoringService()
        self.credential = DefaultAzureCredential()

        # Initialize Azure Monitor clients
        self.logs_client = LogsQueryClient(self.credential)
        self.metrics_client = MetricsQueryClient(self.credential)

        # Storage for metrics
        self.metrics_history: List[PerformanceMetrics] = []
        self.anomalies: List[Dict] = []

    def _load_config(self, config_file: str) -> Dict:
        """Load monitoring configuration"""
        config_path = Path(__file__).parent.parent.parent / config_file
        if config_path.exists():
            import yaml

            with open(config_path, "r") as f:
                return yaml.safe_load(f)
        return {
            "monitoring": {
                "collection_interval": 60,  # seconds
                "retention_days": 30,
                "alert_thresholds": {
                    "response_time_ms": 5000,
                    "error_rate_percent": 5,
                    "llm_token_rate": 1000,
                    "workflow_timeout_rate": 10,
                },
            }
        }

    async def collect_agent_metrics(self) -> Dict[str, AgentMetrics]:
        """Collect metrics for all agents"""
        print("📊 Collecting agent metrics...")

        agents = [
            "bom_generator",
            "inventory_checker",
            "supplier_analyzer",
            "po_creator",
            "validator",
            "orchestrator",
        ]

        metrics = {}
        for agent_name in agents:
            try:
                agent_metrics = await self.monitoring_service.get_agent_metrics(
                    agent_name=agent_name, time_window_minutes=5
                )
                metrics[agent_name] = agent_metrics

                # Check for anomalies
                self._check_agent_anomalies(agent_name, agent_metrics)

            except Exception as e:
                print(f"⚠️ Failed to collect metrics for {agent_name}: {str(e)}")

        return metrics

    async def collect_workflow_metrics(self) -> Dict[str, WorkflowMetrics]:
        """Collect metrics for all workflows"""
        print("🔄 Collecting workflow metrics...")

        workflows = [
            "bom_generation",
            "inventory_check",
            "supplier_analysis",
            "po_creation",
            "full_supply_chain",
        ]

        metrics = {}
        for workflow_name in workflows:
            try:
                workflow_metrics = await self.monitoring_service.get_workflow_metrics(
                    workflow_name=workflow_name, time_window_minutes=15
                )
                metrics[workflow_name] = workflow_metrics

                # Check for anomalies
                self._check_workflow_anomalies(workflow_name, workflow_metrics)

            except Exception as e:
                print(f"⚠️ Failed to collect metrics for {workflow_name}: {str(e)}")

        return metrics

    async def collect_system_metrics(self) -> Dict[str, float]:
        """Collect system-level metrics"""
        print("💻 Collecting system metrics...")

        system_metrics = {}

        try:
            # CPU and Memory from Azure Metrics
            _resource_id = self.config["azure"]["monitor"]["resource_id"]

            # Get CPU percentage
            cpu_query = "Perf | where ObjectName == 'Processor' and CounterName == '% Processor Time'"
            cpu_result = self.logs_client.query_workspace(
                workspace_id=self.config["azure"]["monitor"]["workspace_id"],
                query=cpu_query,
                timespan=timedelta(minutes=5),
            )

            if cpu_result.tables:
                cpu_values = [row[0] for row in cpu_result.tables[0].rows]
                system_metrics["cpu_percent"] = (
                    statistics.mean(cpu_values) if cpu_values else 0
                )

            # Get Memory usage
            memory_query = "Perf | where ObjectName == 'Memory' and CounterName == 'Available MBytes'"
            memory_result = self.logs_client.query_workspace(
                workspace_id=self.config["azure"]["monitor"]["workspace_id"],
                query=memory_query,
                timespan=timedelta(minutes=5),
            )

            if memory_result.tables:
                memory_values = [row[0] for row in memory_result.tables[0].rows]
                system_metrics["available_memory_mb"] = (
                    statistics.mean(memory_values) if memory_values else 0
                )

            # Get response time metrics
            response_times = await self.monitoring_service.get_average_response_time(
                time_window_minutes=5
            )
            system_metrics["avg_response_time_ms"] = response_times

        except Exception as e:
            print(f"⚠️ Failed to collect system metrics: {str(e)}")

        return system_metrics

    async def collect_llm_metrics(self) -> Dict[str, Any]:
        """Collect LLM usage and performance metrics"""
        print("🧠 Collecting LLM metrics...")

        llm_metrics = {}

        try:
            # Get token usage from Azure OpenAI
            from openai import AzureOpenAI

            _client = AzureOpenAI(
                azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
                api_key=os.getenv("AZURE_OPENAI_KEY"),
                api_version="2024-02-01",
            )

            # This would require custom logging or using Azure Monitor
            # For now, we'll get metrics from our monitoring service
            llm_stats = await self.monitoring_service.get_llm_usage_stats(
                time_window_minutes=60
            )

            llm_metrics.update(llm_stats)

            # Check for rate limiting or high token usage
            total_tokens = llm_stats.get("total_tokens_used", 0)
            if (
                total_tokens
                > self.config["monitoring"]["alert_thresholds"]["llm_token_rate"]
            ):
                self.anomalies.append(
                    {
                        "timestamp": datetime.now(),
                        "type": "llm_high_usage",
                        "metric": "total_tokens_used",
                        "value": total_tokens,
                        "threshold": self.config["monitoring"]["alert_thresholds"][
                            "llm_token_rate"
                        ],
                    }
                )

        except Exception as e:
            print(f"⚠️ Failed to collect LLM metrics: {str(e)}")

        return llm_metrics

    def _check_agent_anomalies(self, agent_name: str, metrics: AgentMetrics):
        """Check for anomalies in agent metrics"""
        thresholds = self.config["monitoring"]["alert_thresholds"]

        # Check response time
        if metrics.avg_response_time_ms > thresholds["response_time_ms"]:
            self.anomalies.append(
                {
                    "timestamp": datetime.now(),
                    "agent": agent_name,
                    "type": "high_response_time",
                    "metric": "avg_response_time_ms",
                    "value": metrics.avg_response_time_ms,
                    "threshold": thresholds["response_time_ms"],
                }
            )

        # Check error rate
        if metrics.total_requests > 0:
            error_rate = (metrics.error_count / metrics.total_requests) * 100
            if error_rate > thresholds["error_rate_percent"]:
                self.anomalies.append(
                    {
                        "timestamp": datetime.now(),
                        "agent": agent_name,
                        "type": "high_error_rate",
                        "metric": "error_rate_percent",
                        "value": error_rate,
                        "threshold": thresholds["error_rate_percent"],
                    }
                )

    def _check_workflow_anomalies(self, workflow_name: str, metrics: WorkflowMetrics):
        """Check for anomalies in workflow metrics"""
        thresholds = self.config["monitoring"]["alert_thresholds"]

        # Check timeout rate
        if metrics.total_executions > 0:
            timeout_rate = (metrics.timeout_count / metrics.total_executions) * 100
            if timeout_rate > thresholds["workflow_timeout_rate"]:
                self.anomalies.append(
                    {
                        "timestamp": datetime.now(),
                        "workflow": workflow_name,
                        "type": "high_timeout_rate",
                        "metric": "timeout_rate_percent",
                        "value": timeout_rate,
                        "threshold": thresholds["workflow_timeout_rate"],
                    }
                )

    async def collect_all_metrics(self) -> PerformanceMetrics:
        """Collect all performance metrics"""
        print("\n" + "=" * 60)
        print(
            f"📈 Performance Monitoring - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        print("=" * 60)

        # Collect metrics concurrently
        agent_metrics, workflow_metrics, system_metrics, llm_metrics = (
            await asyncio.gather(
                self.collect_agent_metrics(),
                self.collect_workflow_metrics(),
                self.collect_system_metrics(),
                self.collect_llm_metrics(),
            )
        )

        metrics = PerformanceMetrics(
            timestamp=datetime.now(),
            agent_metrics=agent_metrics,
            workflow_metrics=workflow_metrics,
            system_metrics=system_metrics,
            llm_metrics=llm_metrics,
        )

        self.metrics_history.append(metrics)

        # Keep only recent history
        retention_days = self.config["monitoring"]["retention_days"]
        cutoff_time = datetime.now() - timedelta(days=retention_days)
        self.metrics_history = [
            m for m in self.metrics_history if m.timestamp > cutoff_time
        ]

        return metrics

    def generate_report(self, metrics: PerformanceMetrics) -> Dict[str, Any]:
        """Generate performance report"""
        print("\n📋 Generating performance report...")

        report = {
            "timestamp": metrics.timestamp.isoformat(),
            "summary": {
                "agents_monitored": len(metrics.agent_metrics),
                "workflows_monitored": len(metrics.workflow_metrics),
                "anomalies_detected": len(self.anomalies),
                "system_health": self._calculate_system_health(metrics),
            },
            "agent_performance": {},
            "workflow_performance": {},
            "system_performance": metrics.system_metrics,
            "llm_performance": metrics.llm_metrics,
            "anomalies": self.anomalies[-10:],  # Last 10 anomalies
            "recommendations": [],
        }

        # Agent performance details
        for agent_name, agent_metric in metrics.agent_metrics.items():
            report["agent_performance"][agent_name] = {
                "total_requests": agent_metric.total_requests,
                "success_rate": agent_metric.success_rate,
                "avg_response_time_ms": agent_metric.avg_response_time_ms,
                "error_count": agent_metric.error_count,
            }

        # Workflow performance details
        for workflow_name, workflow_metric in metrics.workflow_metrics.items():
            report["workflow_performance"][workflow_name] = {
                "total_executions": workflow_metric.total_executions,
                "success_rate": workflow_metric.success_rate,
                "avg_duration_ms": workflow_metric.avg_duration_ms,
                "timeout_count": workflow_metric.timeout_count,
            }

        # Generate recommendations
        report["recommendations"] = self._generate_recommendations(metrics)

        return report

    def _calculate_system_health(self, metrics: PerformanceMetrics) -> str:
        """Calculate overall system health"""
        if self.anomalies:
            return "degraded"

        # Check critical metrics
        if metrics.system_metrics.get("cpu_percent", 0) > 80:
            return "degraded"

        if metrics.system_metrics.get("avg_response_time_ms", 0) > 10000:
            return "degraded"

        # Check agent success rates
        for agent_metric in metrics.agent_metrics.values():
            if agent_metric.success_rate < 90:
                return "degraded"

        return "healthy"

    def _generate_recommendations(self, metrics: PerformanceMetrics) -> List[str]:
        """Generate recommendations based on metrics"""
        recommendations = []

        # Check for high response times
        slow_agents = []
        for agent_name, agent_metric in metrics.agent_metrics.items():
            if agent_metric.avg_response_time_ms > 3000:
                slow_agents.append(agent_name)

        if slow_agents:
            recommendations.append(
                f"Optimize response time for agents: {', '.join(slow_agents)}"
            )

        # Check for high error rates
        error_prone_agents = []
        for agent_name, agent_metric in metrics.agent_metrics.items():
            if agent_metric.total_requests > 10 and agent_metric.error_count > 5:
                error_prone_agents.append(agent_name)

        if error_prone_agents:
            recommendations.append(
                f"Investigate errors for agents: {', '.join(error_prone_agents)}"
            )

        # Check LLM token usage
        if metrics.llm_metrics.get("total_tokens_used", 0) > 50000:
            recommendations.append(
                "Consider implementing response caching for frequent LLM queries"
            )

        # Check system resources
        if metrics.system_metrics.get("cpu_percent", 0) > 70:
            recommendations.append(
                "Consider scaling up compute resources due to high CPU usage"
            )

        return recommendations

    def save_report(self, report: Dict[str, Any]) -> str:
        """Save report to file"""
        reports_dir = Path(__file__).parent.parent.parent / "logs/reports"
        reports_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = reports_dir / f"performance_report_{timestamp}.json"

        with open(report_file, "w") as f:
            json.dump(report, f, indent=2)

        print(f"💾 Report saved: {report_file}")
        return str(report_file)

    def create_visualizations(self, metrics: PerformanceMetrics, report_path: str):
        """Create visualization charts for metrics"""
        print("\n📊 Creating visualizations...")

        viz_dir = Path(__file__).parent.parent.parent / "logs/visualizations"
        viz_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Set style
        plt.style.use("seaborn-v0_8-darkgrid")
        sns.set_palette("husl")

        # 1. Agent Response Time Chart
        fig1, ax1 = plt.subplots(figsize=(12, 6))
        agent_names = list(metrics.agent_metrics.keys())
        response_times = [
            m.avg_response_time_ms for m in metrics.agent_metrics.values()
        ]

        bars = ax1.bar(agent_names, response_times)
        ax1.axhline(
            y=3000, color="r", linestyle="--", alpha=0.5, label="Threshold (3000ms)"
        )
        ax1.set_ylabel("Response Time (ms)")
        ax1.set_title("Agent Response Times")
        ax1.tick_params(axis="x", rotation=45)
        ax1.legend()

        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax1.text(
                bar.get_x() + bar.get_width() / 2.0,
                height + 50,
                f"{int(height)}ms",
                ha="center",
                va="bottom",
                fontsize=9,
            )

        plt.tight_layout()
        plt.savefig(viz_dir / f"agent_response_times_{timestamp}.png", dpi=150)
        plt.close(fig1)

        # 2. Workflow Success Rates Chart
        fig2, ax2 = plt.subplots(figsize=(10, 6))
        workflow_names = list(metrics.workflow_metrics.keys())
        success_rates = [m.success_rate for m in metrics.workflow_metrics.values()]

        colors = [
            "green" if rate > 90 else "orange" if rate > 75 else "red"
            for rate in success_rates
        ]

        bars = ax2.bar(workflow_names, success_rates, color=colors)
        ax2.axhline(y=90, color="g", linestyle="--", alpha=0.5, label="Target (90%)")
        ax2.set_ylabel("Success Rate (%)")
        ax2.set_title("Workflow Success Rates")
        ax2.set_ylim(0, 100)
        ax2.tick_params(axis="x", rotation=45)
        ax2.legend()

        plt.tight_layout()
        plt.savefig(viz_dir / f"workflow_success_rates_{timestamp}.png", dpi=150)
        plt.close(fig2)

        # 3. System Metrics Time Series (if we have history)
        if len(self.metrics_history) > 1:
            fig3, (ax3, ax4) = plt.subplots(2, 1, figsize=(12, 10))

            # CPU Usage over time
            timestamps = [m.timestamp for m in self.metrics_history[-10:]]
            cpu_values = [
                m.system_metrics.get("cpu_percent", 0)
                for m in self.metrics_history[-10:]
            ]

            ax3.plot(timestamps, cpu_values, marker="o", linewidth=2)
            ax3.axhline(
                y=70, color="r", linestyle="--", alpha=0.5, label="Warning (70%)"
            )
            ax3.set_ylabel("CPU Usage (%)")
            ax3.set_title("CPU Usage Over Time")
            ax3.tick_params(axis="x", rotation=45)
            ax3.legend()
            ax3.grid(True, alpha=0.3)

            # Response Time over time
            response_times = [
                m.system_metrics.get("avg_response_time_ms", 0)
                for m in self.metrics_history[-10:]
            ]

            ax4.plot(
                timestamps, response_times, marker="s", linewidth=2, color="orange"
            )
            ax4.axhline(
                y=5000, color="r", linestyle="--", alpha=0.5, label="Threshold (5000ms)"
            )
            ax4.set_ylabel("Avg Response Time (ms)")
            ax4.set_title("System Response Time Over Time")
            ax4.tick_params(axis="x", rotation=45)
            ax4.legend()
            ax4.grid(True, alpha=0.3)

            plt.tight_layout()
            plt.savefig(viz_dir / f"system_metrics_trend_{timestamp}.png", dpi=150)
            plt.close(fig3)

        print(f"📈 Visualizations saved to: {viz_dir}")

    async def continuous_monitoring(self, interval_seconds: int = 60):
        """Run continuous monitoring"""
        print("🔍 Starting continuous monitoring...")
        print(f"📊 Collection interval: {interval_seconds} seconds")
        print("Press Ctrl+C to stop\n")

        try:
            while True:
                try:
                    # Collect metrics
                    metrics = await self.collect_all_metrics()

                    # Generate report
                    report = self.generate_report(metrics)

                    # Save report
                    report_path = self.save_report(report)

                    # Create visualizations
                    self.create_visualizations(metrics, report_path)

                    # Print summary
                    print("\n📋 Summary:")
                    print(f"  Agents: {len(metrics.agent_metrics)} monitored")
                    print(f"  Workflows: {len(metrics.workflow_metrics)} monitored")
                    print(f"  System Health: {report['summary']['system_health']}")
                    print(f"  Anomalies: {len(self.anomalies)} detected")

                    if report["recommendations"]:
                        print("\n💡 Recommendations:")
                        for rec in report["recommendations"]:
                            print(f"  • {rec}")

                    print("\n" + "-" * 40)

                except Exception as e:
                    print(f"⚠️ Monitoring error: {str(e)}")

                # Wait for next interval
                await asyncio.sleep(interval_seconds)

        except KeyboardInterrupt:
            print("\n\n🛑 Monitoring stopped by user")

            # Generate final summary
            if self.metrics_history:
                print("\n📈 Final Summary:")
                print(f"  Total collections: {len(self.metrics_history)}")
                print(f"  Total anomalies: {len(self.anomalies)}")

                if self.anomalies:
                    print("\n🚨 Recent anomalies:")
                    for anomaly in self.anomalies[-5:]:
                        print(
                            f"  • {anomaly['type']} - {anomaly.get('agent', anomaly.get('workflow', 'System'))}"
                        )


async def main():
    parser = argparse.ArgumentParser(
        description="Monitor AeroTurbine Solutions performance"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Monitoring interval in seconds (default: 60)",
    )
    parser.add_argument(
        "--single-run",
        action="store_true",
        help="Run once instead of continuous monitoring",
    )
    parser.add_argument(
        "--visualize", action="store_true", help="Create visualizations"
    )
    parser.add_argument(
        "--config",
        default="config/monitoring_config.yaml",
        help="Path to monitoring configuration",
    )

    args = parser.parse_args()

    monitor = PerformanceMonitor(args.config)

    if args.single_run:
        # Run once
        metrics = await monitor.collect_all_metrics()
        report = monitor.generate_report(metrics)
        report_path = monitor.save_report(report)

        if args.visualize:
            monitor.create_visualizations(metrics, report_path)

        print(f"\n✅ Monitoring completed. Report saved to: {report_path}")
    else:
        # Continuous monitoring
        await monitor.continuous_monitoring(args.interval)


if __name__ == "__main__":
    asyncio.run(main())
