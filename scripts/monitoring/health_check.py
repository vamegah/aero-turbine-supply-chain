#!/usr/bin/env python3
"""
Health Check Script for AeroTurbine Solutions
Performs comprehensive health checks on all system components
"""

import argparse
import asyncio
import json
import os
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiohttp
import psutil
from azure.identity import DefaultAzureCredential

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.services.monitoring_service import MonitoringService


class HealthStatus(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class HealthCheckResult:
    component: str
    status: HealthStatus
    message: str
    response_time_ms: Optional[float] = None
    details: Optional[Dict] = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class HealthChecker:
    def __init__(self, config_file: str = "config/health_config.yaml"):
        self.config = self._load_config(config_file)
        self.results: List[HealthCheckResult] = []
        self.monitoring_service = MonitoringService()
        self.credential = (
            DefaultAzureCredential() if self._is_azure_environment() else None
        )

    def _load_config(self, config_file: str) -> Dict:
        """Load health check configuration"""
        config_path = Path(__file__).parent.parent.parent / config_file
        if config_path.exists():
            import yaml

            with open(config_path, "r") as f:
                return yaml.safe_load(f)
        return {
            "health_checks": {
                "timeout_seconds": 10,
                "retry_attempts": 3,
                "critical_components": [
                    "api_service",
                    "database",
                    "azure_openai",
                    "key_vault",
                ],
            }
        }

    def _is_azure_environment(self) -> bool:
        """Check if running in Azure environment"""
        return bool(os.getenv("AZURE_OPENAI_ENDPOINT"))

    async def check_api_service(self) -> HealthCheckResult:
        """Check API service health"""
        component = "api_service"

        try:
            base_url = self.config.get("api", {}).get(
                "base_url", "http://localhost:8000"
            )
            if not base_url.startswith("http"):
                base_url = f"http://{base_url}"

            health_url = f"{base_url}/api/health"
            detailed_url = f"{base_url}/api/health/detailed"

            async with aiohttp.ClientSession() as session:
                start_time = datetime.now()

                # Try detailed health first
                try:
                    async with session.get(detailed_url, timeout=10) as response:
                        response_time = (
                            datetime.now() - start_time
                        ).total_seconds() * 1000

                        if response.status == 200:
                            data = await response.json()

                            if data.get("status") == "healthy":
                                return HealthCheckResult(
                                    component=component,
                                    status=HealthStatus.HEALTHY,
                                    message="API service is healthy",
                                    response_time_ms=response_time,
                                    details=data,
                                )
                            else:
                                return HealthCheckResult(
                                    component=component,
                                    status=HealthStatus.DEGRADED,
                                    message=f"API service is {data.get('status')}",
                                    response_time_ms=response_time,
                                    details=data,
                                )
                except aiohttp.ClientError:
                    pass

                # Fall back to basic health check
                start_time = datetime.now()
                async with session.get(health_url, timeout=5) as response:
                    response_time = (datetime.now() - start_time).total_seconds() * 1000

                    if response.status == 200:
                        data = await response.json()
                        return HealthCheckResult(
                            component=component,
                            status=HealthStatus.HEALTHY,
                            message="API service is responding",
                            response_time_ms=response_time,
                            details=data,
                        )
                    else:
                        return HealthCheckResult(
                            component=component,
                            status=HealthStatus.UNHEALTHY,
                            message=f"API returned status {response.status}",
                            response_time_ms=response_time,
                        )

        except Exception as e:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.UNHEALTHY,
                message=f"API service check failed: {str(e)}",
            )

    async def check_database(self) -> HealthCheckResult:
        """Check database connectivity and performance"""
        component = "database"

        try:
            # Import here to avoid circular imports
            from src.services.cosmos_service import CosmosDBService

            service = CosmosDBService()
            start_time = datetime.now()

            # Test connection
            is_connected = await service.test_connection()
            response_time = (datetime.now() - start_time).total_seconds() * 1000

            if is_connected:
                # Get database stats
                stats = await service.get_database_stats()

                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.HEALTHY,
                    message="Database connection successful",
                    response_time_ms=response_time,
                    details=stats,
                )
            else:
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.UNHEALTHY,
                    message="Database connection failed",
                    response_time_ms=response_time,
                )

        except Exception as e:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.UNHEALTHY,
                message=f"Database check failed: {str(e)}",
            )

    async def check_azure_openai(self) -> HealthCheckResult:
        """Check Azure OpenAI service"""
        component = "azure_openai"

        try:
            from openai import AzureOpenAI

            endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
            api_key = os.getenv("AZURE_OPENAI_KEY")
            deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4")

            if not endpoint or not api_key:
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.UNKNOWN,
                    message="Azure OpenAI credentials not configured",
                )

            client = AzureOpenAI(
                azure_endpoint=endpoint, api_key=api_key, api_version="2024-02-01"
            )

            start_time = datetime.now()

            # Test with a simple completion
            response = client.chat.completions.create(
                model=deployment,
                messages=[{"role": "user", "content": "Hello, are you working?"}],
                max_tokens=10,
                temperature=0,
            )

            response_time = (datetime.now() - start_time).total_seconds() * 1000

            if response.choices:
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.HEALTHY,
                    message="Azure OpenAI service is responsive",
                    response_time_ms=response_time,
                    details={
                        "model": deployment,
                        "response_id": response.id,
                        "finish_reason": response.choices[0].finish_reason,
                    },
                )
            else:
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.DEGRADED,
                    message="Azure OpenAI returned empty response",
                    response_time_ms=response_time,
                )

        except Exception as e:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.UNHEALTHY,
                message=f"Azure OpenAI check failed: {str(e)}",
            )

    async def check_key_vault(self) -> HealthCheckResult:
        """Check Azure Key Vault connectivity"""
        component = "key_vault"

        try:
            from azure.keyvault.secrets import SecretClient

            vault_name = os.getenv("KEY_VAULT_NAME")

            if not vault_name or not self.credential:
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.UNKNOWN,
                    message="Key Vault not configured for health check",
                )

            vault_url = f"https://{vault_name}.vault.azure.net/"
            client = SecretClient(vault_url=vault_url, credential=self.credential)

            start_time = datetime.now()

            # List secrets (without reading them)
            secrets = client.list_properties_of_secrets()
            secret_count = sum(1 for _ in secrets)

            response_time = (datetime.now() - start_time).total_seconds() * 1000

            return HealthCheckResult(
                component=component,
                status=HealthStatus.HEALTHY,
                message=f"Key Vault accessible with {secret_count} secrets",
                response_time_ms=response_time,
                details={"secret_count": secret_count},
            )

        except Exception as e:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.UNHEALTHY,
                message=f"Key Vault check failed: {str(e)}",
            )

    async def check_agents(self) -> HealthCheckResult:
        """Check agent system health"""
        component = "agent_system"

        try:
            # Get agent metrics from monitoring service
            agents = [
                "bom_generator",
                "inventory_checker",
                "supplier_analyzer",
                "po_creator",
                "validator",
                "orchestrator",
            ]

            unhealthy_agents = []
            agent_details = {}

            for agent_name in agents:
                try:
                    metrics = await self.monitoring_service.get_agent_metrics(
                        agent_name=agent_name, time_window_minutes=15
                    )

                    agent_details[agent_name] = {
                        "total_requests": metrics.total_requests,
                        "success_rate": metrics.success_rate,
                        "avg_response_time_ms": metrics.avg_response_time_ms,
                    }

                    if metrics.success_rate < 80:  # Threshold
                        unhealthy_agents.append(agent_name)

                except Exception:
                    unhealthy_agents.append(agent_name)

            if not unhealthy_agents:
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.HEALTHY,
                    message="All agents are operational",
                    details={"agents": agent_details},
                )
            elif len(unhealthy_agents) < len(agents) / 2:  # Less than half unhealthy
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.DEGRADED,
                    message=f"Some agents are underperforming: {', '.join(unhealthy_agents)}",
                    details={
                        "agents": agent_details,
                        "unhealthy_agents": unhealthy_agents,
                    },
                )
            else:
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.UNHEALTHY,
                    message=f"Multiple agents are unhealthy: {', '.join(unhealthy_agents)}",
                    details={
                        "agents": agent_details,
                        "unhealthy_agents": unhealthy_agents,
                    },
                )

        except Exception as e:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.UNKNOWN,
                message=f"Agent system check failed: {str(e)}",
            )

    async def check_workflows(self) -> HealthCheckResult:
        """Check workflow system health"""
        component = "workflow_system"

        try:
            workflows = [
                "bom_generation",
                "inventory_check",
                "supplier_analysis",
                "po_creation",
                "full_supply_chain",
            ]

            failing_workflows = []
            workflow_details = {}

            for workflow_name in workflows:
                try:
                    metrics = await self.monitoring_service.get_workflow_metrics(
                        workflow_name=workflow_name, time_window_minutes=30
                    )

                    workflow_details[workflow_name] = {
                        "total_executions": metrics.total_executions,
                        "success_rate": metrics.success_rate,
                        "avg_duration_ms": metrics.avg_duration_ms,
                    }

                    if metrics.success_rate < 75:  # Threshold for workflows
                        failing_workflows.append(workflow_name)

                except Exception:
                    failing_workflows.append(workflow_name)

            if not failing_workflows:
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.HEALTHY,
                    message="All workflows are operational",
                    details={"workflows": workflow_details},
                )
            elif (
                len(failing_workflows) < len(workflows) / 3
            ):  # Less than one third failing
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.DEGRADED,
                    message=f"Some workflows are failing: {', '.join(failing_workflows)}",
                    details={
                        "workflows": workflow_details,
                        "failing_workflows": failing_workflows,
                    },
                )
            else:
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.UNHEALTHY,
                    message=f"Multiple workflows are failing: {', '.join(failing_workflows)}",
                    details={
                        "workflows": workflow_details,
                        "failing_workflows": failing_workflows,
                    },
                )

        except Exception as e:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.UNKNOWN,
                message=f"Workflow system check failed: {str(e)}",
            )

    async def check_system_resources(self) -> HealthCheckResult:
        """Check system resource utilization"""
        component = "system_resources"

        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)

            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent

            # Disk usage
            disk = psutil.disk_usage("/")
            disk_percent = disk.percent

            # Network connections
            connections = len(psutil.net_connections())

            details = {
                "cpu_percent": cpu_percent,
                "memory_percent": memory_percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_percent": disk_percent,
                "disk_free_gb": disk.free / (1024**3),
                "network_connections": connections,
            }

            # Determine status based on thresholds
            warnings = []

            if cpu_percent > 85:
                warnings.append(f"High CPU usage: {cpu_percent}%")
            if memory_percent > 90:
                warnings.append(f"High memory usage: {memory_percent}%")
            if disk_percent > 90:
                warnings.append(f"Low disk space: {disk_percent}% used")

            if not warnings:
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.HEALTHY,
                    message="System resources are within normal limits",
                    details=details,
                )
            elif len(warnings) == 1:
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.DEGRADED,
                    message=warnings[0],
                    details=details,
                )
            else:
                return HealthCheckResult(
                    component=component,
                    status=HealthStatus.UNHEALTHY,
                    message=f"Multiple resource issues: {', '.join(warnings)}",
                    details=details,
                )

        except Exception as e:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.UNKNOWN,
                message=f"Resource check failed: {str(e)}",
            )

    async def check_external_dependencies(self) -> HealthCheckResult:
        """Check external dependencies"""
        component = "external_dependencies"

        dependencies = self.config.get("external_dependencies", [])
        if not dependencies:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.HEALTHY,
                message="No external dependencies configured",
            )

        failed_deps = []
        dep_details = {}

        for dep in dependencies:
            try:
                url = dep.get("url")
                name = dep.get("name", url)
                timeout = dep.get("timeout", 5)

                start_time = datetime.now()

                async with aiohttp.ClientSession() as session:
                    async with session.get(url, timeout=timeout) as response:
                        response_time = (
                            datetime.now() - start_time
                        ).total_seconds() * 1000

                        dep_details[name] = {
                            "status_code": response.status,
                            "response_time_ms": response_time,
                            "url": url,
                        }

                        if response.status >= 400:
                            failed_deps.append(name)

            except Exception as e:
                dep_details[name] = {"error": str(e), "url": url}
                failed_deps.append(name)

        if not failed_deps:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.HEALTHY,
                message="All external dependencies are accessible",
                details={"dependencies": dep_details},
            )
        elif len(failed_deps) < len(dependencies) / 3:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.DEGRADED,
                message=f"Some dependencies failed: {', '.join(failed_deps)}",
                details={"dependencies": dep_details},
            )
        else:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.UNHEALTHY,
                message=f"Multiple dependencies failed: {', '.join(failed_deps)}",
                details={"dependencies": dep_details},
            )

    async def run_all_checks(self) -> List[HealthCheckResult]:
        """Run all health checks concurrently"""
        print("🏥 Running comprehensive health checks...")
        print("=" * 60)

        checks = [
            self.check_api_service(),
            self.check_database(),
            self.check_azure_openai(),
            self.check_key_vault(),
            self.check_agents(),
            self.check_workflows(),
            self.check_system_resources(),
            self.check_external_dependencies(),
        ]

        # Run checks concurrently
        results = await asyncio.gather(*checks, return_exceptions=True)

        # Process results
        self.results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                self.results.append(
                    HealthCheckResult(
                        component=f"check_{i}",
                        status=HealthStatus.UNKNOWN,
                        message=f"Check failed with exception: {str(result)}",
                    )
                )
            else:
                self.results.append(result)

        return self.results

    def generate_summary(self) -> Dict[str, Any]:
        """Generate health check summary"""
        total_checks = len(self.results)
        healthy_checks = sum(
            1 for r in self.results if r.status == HealthStatus.HEALTHY
        )
        degraded_checks = sum(
            1 for r in self.results if r.status == HealthStatus.DEGRADED
        )
        unhealthy_checks = sum(
            1 for r in self.results if r.status == HealthStatus.UNHEALTHY
        )

        # Calculate overall status
        if unhealthy_checks > 0:
            overall_status = HealthStatus.UNHEALTHY
        elif degraded_checks > 0:
            overall_status = HealthStatus.DEGRADED
        elif healthy_checks == total_checks:
            overall_status = HealthStatus.HEALTHY
        else:
            overall_status = HealthStatus.UNKNOWN

        # Check critical components
        critical_components = self.config["health_checks"].get(
            "critical_components", []
        )
        critical_issues = []

        for component in critical_components:
            result = next((r for r in self.results if r.component == component), None)
            if result and result.status != HealthStatus.HEALTHY:
                critical_issues.append(f"{component}: {result.status.value}")

        summary = {
            "timestamp": datetime.now().isoformat(),
            "overall_status": overall_status.value,
            "summary": {
                "total_checks": total_checks,
                "healthy": healthy_checks,
                "degraded": degraded_checks,
                "unhealthy": unhealthy_checks,
            },
            "critical_issues": critical_issues,
            "details": [asdict(r) for r in self.results],
            "recommendations": self._generate_recommendations(),
        }

        return summary

    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations based on health check results"""
        recommendations = []

        for result in self.results:
            if result.status == HealthStatus.UNHEALTHY:
                recommendations.append(
                    f"Investigate and fix {result.component}: {result.message}"
                )
            elif result.status == HealthStatus.DEGRADED:
                recommendations.append(f"Monitor {result.component}: {result.message}")

        # Check response times
        slow_components = []
        for result in self.results:
            if result.response_time_ms and result.response_time_ms > 5000:  # 5 seconds
                slow_components.append(
                    f"{result.component} ({result.response_time_ms:.0f}ms)"
                )

        if slow_components:
            recommendations.append(
                f"Optimize response times for: {', '.join(slow_components)}"
            )

        return recommendations

    def print_results(self, summary: Dict[str, Any]):
        """Print health check results in a readable format"""
        print("\n" + "=" * 60)
        print("📋 HEALTH CHECK RESULTS")
        print("=" * 60)

        # Overall status with emoji
        status_emoji = {
            "healthy": "✅",
            "degraded": "⚠️",
            "unhealthy": "❌",
            "unknown": "❓",
        }

        overall_status = summary["overall_status"]
        print(
            f"\nOverall Status: {status_emoji[overall_status]} {overall_status.upper()}"
        )

        # Summary counts
        stats = summary["summary"]
        print("\nChecks Summary:")
        print(f"  ✅ Healthy: {stats['healthy']}/{stats['total_checks']}")
        print(f"  ⚠️  Degraded: {stats['degraded']}/{stats['total_checks']}")
        print(f"  ❌ Unhealthy: {stats['unhealthy']}/{stats['total_checks']}")

        # Critical issues
        if summary["critical_issues"]:
            print("\n🚨 CRITICAL ISSUES:")
            for issue in summary["critical_issues"]:
                print(f"  • {issue}")

        # Detailed results
        print("\n📊 DETAILED RESULTS:")
        print("-" * 60)

        for detail in summary["details"]:
            component = detail["component"]
            status = detail["status"]
            message = detail["message"]
            response_time = detail.get("response_time_ms")

            emoji = status_emoji.get(status, "❓")

            if response_time:
                print(f"{emoji} {component}: {status}")
                print(f"   Response: {response_time:.0f}ms | {message}")
            else:
                print(f"{emoji} {component}: {status}")
                print(f"   {message}")

            # Show some details if available
            if detail.get("details"):
                details = detail["details"]
                if isinstance(details, dict):
                    important_keys = [
                        "success_rate",
                        "total_requests",
                        "secret_count",
                        "cpu_percent",
                    ]
                    for key in important_keys:
                        if key in details:
                            value = details[key]
                            if isinstance(value, float):
                                print(
                                    f"   {key.replace('_', ' ').title()}: {value:.1f}"
                                )
                            else:
                                print(f"   {key.replace('_', ' ').title()}: {value}")

            print()

        # Recommendations
        if summary["recommendations"]:
            print("\n💡 RECOMMENDATIONS:")
            for rec in summary["recommendations"]:
                print(f"  • {rec}")

        print("\n" + "=" * 60)

    def save_report(self, summary: Dict[str, Any]) -> str:
        """Save health check report to file"""
        reports_dir = Path(__file__).parent.parent.parent / "logs/health_checks"
        reports_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = reports_dir / f"health_check_{timestamp}.json"

        with open(report_file, "w") as f:
            json.dump(summary, f, indent=2)

        # Also save as human-readable text
        text_file = reports_dir / f"health_check_{timestamp}.txt"
        with open(text_file, "w") as f:
            f.write(f"Health Check Report - {timestamp}\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Overall Status: {summary['overall_status'].upper()}\n\n")

            for detail in summary["details"]:
                f.write(f"{detail['component']}: {detail['status']}\n")
                f.write(f"  {detail['message']}\n\n")

        print("\n💾 Reports saved:")
        print(f"  JSON: {report_file}")
        print(f"  Text: {text_file}")

        return str(report_file)


async def main():
    parser = argparse.ArgumentParser(
        description="Run health checks for AeroTurbine Solutions"
    )
    parser.add_argument(
        "--component",
        choices=[
            "all",
            "api",
            "database",
            "openai",
            "keyvault",
            "agents",
            "workflows",
            "system",
            "dependencies",
        ],
        default="all",
        help="Specific component to check",
    )
    parser.add_argument(
        "--output",
        choices=["console", "json", "both"],
        default="both",
        help="Output format",
    )
    parser.add_argument(
        "--config",
        default="config/health_config.yaml",
        help="Path to health check configuration",
    )
    parser.add_argument(
        "--continuous", action="store_true", help="Run continuous health checks"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=300,
        help="Interval for continuous checks in seconds",
    )

    args = parser.parse_args()

    checker = HealthChecker(args.config)

    if args.continuous:
        print("🔍 Starting continuous health monitoring...")
        print(f"⏰ Interval: {args.interval} seconds")
        print("Press Ctrl+C to stop\n")

        try:
            while True:
                await checker.run_all_checks()
                summary = checker.generate_summary()
                checker.print_results(summary)

                if args.output in ["json", "both"]:
                    checker.save_report(summary)

                print(f"\n⏳ Next check in {args.interval} seconds...")
                print("-" * 60 + "\n")

                await asyncio.sleep(args.interval)

        except KeyboardInterrupt:
            print("\n\n🛑 Health monitoring stopped by user")
    else:
        # Run specific or all checks
        if args.component == "all":
            await checker.run_all_checks()
        else:
            # Run specific check
            check_methods = {
                "api": checker.check_api_service,
                "database": checker.check_database,
                "openai": checker.check_azure_openai,
                "keyvault": checker.check_key_vault,
                "agents": checker.check_agents,
                "workflows": checker.check_workflows,
                "system": checker.check_system_resources,
                "dependencies": checker.check_external_dependencies,
            }

            method = check_methods.get(args.component)
            if method:
                result = await method()
                checker.results = [result]
            else:
                print(f"❌ Unknown component: {args.component}")
                return

        # Generate and display results
        summary = checker.generate_summary()

        if args.output in ["console", "both"]:
            checker.print_results(summary)

        if args.output in ["json", "both"]:
            _report_path = checker.save_report(summary)

        # Return exit code based on overall status
        if summary["overall_status"] == "unhealthy":
            sys.exit(1)
        elif summary["overall_status"] == "degraded":
            sys.exit(2)
        else:
            sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())
