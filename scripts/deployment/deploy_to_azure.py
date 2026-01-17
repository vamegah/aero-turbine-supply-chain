#!/usr/bin/env python3
"""
Deployment Script for AeroTurbine Solutions
Deploys the multi-agent system to Azure
"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict

import requests
import yaml
import tempfile

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))


class AzureDeployer:
    def __init__(self, config_file: str = "config/azure_config.yaml"):
        self.config_file = config_file
        self.config = self._load_config()
        self.deployment_log = []
        self.start_time = datetime.now()

    def _load_config(self) -> Dict:
        """Load configuration from YAML file"""
        config_path = Path(__file__).parent.parent.parent / self.config_file
        with open(config_path, "r") as f:
            return yaml.safe_load(f)

    def log_step(self, step: str, status: str, message: str = ""):
        """Log deployment step"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = {
            "timestamp": timestamp,
            "step": step,
            "status": status,
            "message": message,
        }
        self.deployment_log.append(log_entry)
        print(f"[{timestamp}] {step}: {status} - {message}")

    def build_docker_image(self) -> bool:
        """Build Docker image for the application"""
        print("🐳 Building Docker image...")

        dockerfile_path = (
            Path(__file__).parent.parent.parent / "infrastructure/docker/Dockerfile"
        )
        registry = self.config["docker"]["registry"]
        img_name = self.config["docker"]["image_name"]
        tag = self.config["docker"]["tag"]
        image_name = f"{registry}/{img_name}:{tag}"

        build_cmd = [
            "docker",
            "build",
            "-f",
            str(dockerfile_path),
            "-t",
            image_name,
            ".",
        ]

        try:
            self.log_step("Docker Build", "STARTED", f"Building image: {image_name}")
            _result = subprocess.run(
                build_cmd, capture_output=True, text=True, check=True
            )
            self.log_step("Docker Build", "COMPLETED", "Image built successfully")
            return True
        except subprocess.CalledProcessError as e:
            self.log_step("Docker Build", "FAILED", f"Build error: {e.stderr}")
            return False

    def push_to_acr(self) -> bool:
        """Push Docker image to Azure Container Registry"""
        print("📤 Pushing to Azure Container Registry...")

        acr_config = self.config["azure"]["container_registry"]
        acr_name = acr_config["name"]
        img_name = self.config["docker"]["image_name"]
        tag = self.config["docker"]["tag"]
        image_name = f"{acr_name}.azurecr.io/{img_name}:{tag}"

        # Tag image
        tag_cmd = [
            "docker",
            "tag",
            f"{self.config['docker']['registry']}/{self.config['docker']['image_name']}:{self.config['docker']['tag']}",
            image_name,
        ]

        # Login to ACR
        login_cmd = ["az", "acr", "login", "--name", acr_config["name"]]

        # Push to ACR
        push_cmd = ["docker", "push", image_name]

        try:
            self.log_step("ACR Login", "STARTED", f"Logging into {acr_config['name']}")
            subprocess.run(login_cmd, capture_output=True, text=True, check=True)
            self.log_step("ACR Login", "COMPLETED", "Login successful")

            self.log_step("Docker Tag", "STARTED", f"Tagging as {image_name}")
            subprocess.run(tag_cmd, capture_output=True, text=True, check=True)
            self.log_step("Docker Tag", "COMPLETED", "Tagging complete")

            self.log_step("ACR Push", "STARTED", "Pushing to ACR")
            _result = subprocess.run(
                push_cmd, capture_output=True, text=True, check=True
            )
            self.log_step("ACR Push", "COMPLETED", "Push successful")
            return True
        except subprocess.CalledProcessError as e:
            self.log_step("ACR Push", "FAILED", f"Push error: {e.stderr}")
            return False

    def deploy_to_aks(self) -> bool:
        """Deploy to Azure Kubernetes Service"""
        print("⚓ Deploying to Azure Kubernetes Service...")

        aks_config = self.config["azure"]["kubernetes"]
        rg_name = self.config["azure"]["resource_group"]["name"]

        # Update Kubernetes manifests with current image
        manifests_dir = (
            Path(__file__).parent.parent.parent / "infrastructure/kubernetes"
        )

        # Update deployment.yaml with new image
        deployment_file = manifests_dir / "deployment.yaml"
        with open(deployment_file, "r") as f:
            deployment = yaml.safe_load(f)

        acr_name = self.config["azure"]["container_registry"]["name"]
        img_name = self.config["docker"]["image_name"]
        tag = self.config["docker"]["tag"]
        image_name = f"{acr_name}.azurecr.io/{img_name}:{tag}"
        deployment["spec"]["template"]["spec"]["containers"][0]["image"] = image_name

        with open(deployment_file, "w") as f:
            yaml.dump(deployment, f)

        # Apply Kubernetes manifests
        try:
            self.log_step("AKS Deploy", "STARTED", "Applying Kubernetes manifests")

            # Set kubectl context
            set_context_cmd = [
                "az",
                "aks",
                "get-credentials",
                "--resource-group",
                rg_name,
                "--name",
                aks_config["cluster_name"],
            ]
            subprocess.run(set_context_cmd, capture_output=True, text=True, check=True)

            # Apply all manifests
            apply_cmd = ["kubectl", "apply", "-f", str(manifests_dir)]
            _result = subprocess.run(
                apply_cmd, capture_output=True, text=True, check=True
            )

            # Wait for rollout
            rollout_cmd = [
                "kubectl",
                "rollout",
                "status",
                "deployment",
                self.config["kubernetes"]["deployment_name"],
                "--timeout",
                "300s",
            ]
            subprocess.run(rollout_cmd, capture_output=True, text=True, check=True)

            self.log_step("AKS Deploy", "COMPLETED", "Deployment successful")
            return True
        except subprocess.CalledProcessError as e:
            self.log_step("AKS Deploy", "FAILED", f"Deployment error: {e.stderr}")
            return False

    def deploy_to_app_service(self) -> bool:
        """Deploy to Azure App Service using ZIP deploy"""
        print("🌐 Deploying to Azure App Service...")

        app_config = self.config["azure"]["app_service"]
        rg_name = self.config["azure"]["resource_group"]["name"]

        # Create ZIP package
        import tempfile
        import zipfile

        project_root = Path(__file__).parent.parent.parent
        excluded_dirs = {
            "__pycache__",
            ".git",
            "venv",
            ".venv",
            "node_modules",
            ".pytest_cache",
        }

        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
            zip_path = tmp.name

        try:
            self.log_step("Package Create", "STARTED", "Creating deployment package")

            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
                for file_path in project_root.rglob("*"):
                    if file_path.is_file():
                        # Skip excluded directories
                        if any(
                            excluded in str(file_path) for excluded in excluded_dirs
                        ):
                            continue

                        # Skip large files
                        if file_path.stat().st_size > 50 * 1024 * 1024:  # 50MB
                            continue

                        arcname = file_path.relative_to(project_root)
                        zipf.write(file_path, arcname)

            self.log_step("Package Create", "COMPLETED", f"Package created: {zip_path}")

            # Deploy to App Service
            self.log_step("App Service Deploy", "STARTED", "Uploading package")

            deploy_cmd = [
                "az",
                "webapp",
                "deployment",
                "source",
                "config-zip",
                "--resource-group",
                rg_name,
                "--name",
                app_config["name"],
                "--src",
                zip_path,
            ]

            _result = subprocess.run(
                deploy_cmd, capture_output=True, text=True, check=True
            )
            self.log_step("App Service Deploy", "COMPLETED", "Deployment successful")

            # Clean up
            os.unlink(zip_path)
            return True
        except Exception as e:
            self.log_step("App Service Deploy", "FAILED", f"Deployment error: {str(e)}")
            if os.path.exists(zip_path):
                os.unlink(zip_path)
            return False

    def run_migrations(self) -> bool:
        """Run database migrations"""
        print("🗃️ Running database migrations...")

        try:
            self.log_step("Migrations", "STARTED", "Applying database migrations")

            # Import and run migrations from src
            migration_script = """
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.services.cosmos_service import CosmosDBService
from src.data_models.schemas import create_containers_if_not_exist

async def run_migrations():
    service = CosmosDBService()
    await service.initialize()
    await create_containers_if_not_exist(service.client)
    print("Migrations completed successfully")

import asyncio
asyncio.run(run_migrations())
"""

            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".py", delete=False
            ) as tmp:
                tmp.write(migration_script)
                tmp_path = tmp.name

            migration_cmd = ["python", tmp_path]
            result = subprocess.run(migration_cmd, capture_output=True, text=True)

            os.unlink(tmp_path)

            if result.returncode == 0:
                self.log_step("Migrations", "COMPLETED", "Database migrations applied")
                return True
            else:
                self.log_step(
                    "Migrations", "FAILED", f"Migration error: {result.stderr}"
                )
                return False
        except Exception as e:
            self.log_step("Migrations", "FAILED", f"Migration error: {str(e)}")
            return False

    def test_deployment(self) -> bool:
        """Test the deployment by calling health endpoint"""
        print("🧪 Testing deployment...")

        app_config = self.config["azure"]["app_service"]
        url = f"https://{app_config['name']}.azurewebsites.net/api/health"

        try:
            self.log_step("Health Check", "STARTED", f"Testing endpoint: {url}")

            for attempt in range(5):  # Retry 5 times
                try:
                    response = requests.get(url, timeout=10)
                    if response.status_code == 200:
                        health_data = response.json()
                        if health_data["status"] == "healthy":
                            self.log_step(
                                "Health Check", "COMPLETED", "Application is healthy"
                            )
                            return True
                    time.sleep(5)  # Wait before retry
                except requests.RequestException:
                    if attempt < 4:
                        time.sleep(5)
                        continue
                    raise

            self.log_step("Health Check", "FAILED", "Health check failed after retries")
            return False
        except Exception as e:
            self.log_step("Health Check", "FAILED", f"Health check error: {str(e)}")
            return False

    def save_deployment_log(self) -> None:
        """Save deployment log to file"""
        log_dir = Path(__file__).parent.parent.parent / "logs/deployments"
        log_dir.mkdir(parents=True, exist_ok=True)

        log_file = (
            log_dir / f"deployment_{self.start_time.strftime('%Y%m%d_%H%M%S')}.json"
        )

        deployment_summary = {
            "start_time": self.start_time.isoformat(),
            "end_time": datetime.now().isoformat(),
            "duration_seconds": (datetime.now() - self.start_time).total_seconds(),
            "config": self.config["environment"],
            "steps": self.deployment_log,
            "success": all(
                step["status"] == "COMPLETED"
                for step in self.deployment_log
                if step["status"] != "STARTED"
            ),
        }

        with open(log_file, "w") as f:
            json.dump(deployment_summary, f, indent=2)

        print(f"📊 Deployment log saved: {log_file}")

    def run_full_deployment(self, target: str = "appservice") -> bool:
        """Execute full deployment pipeline"""
        print("=" * 60)
        print("🚀 AeroTurbine Solutions - Deployment Pipeline")
        print("=" * 60)

        steps = []

        if target == "aks":
            steps = [
                ("Build Docker Image", self.build_docker_image),
                ("Push to ACR", self.push_to_acr),
                ("Deploy to AKS", self.deploy_to_aks),
            ]
        else:  # appservice
            steps = [
                ("Build Docker Image", self.build_docker_image),
                ("Deploy to App Service", self.deploy_to_app_service),
            ]

        # Add common steps
        steps.extend(
            [
                ("Run Migrations", self.run_migrations),
                ("Test Deployment", self.test_deployment),
            ]
        )

        success = True
        for step_name, step_func in steps:
            print(f"\n📋 Step: {step_name}")
            if not step_func():
                success = False
                print(f"❌ {step_name} failed")
                break

        # Save deployment log
        self.save_deployment_log()

        if success:
            print("\n" + "=" * 60)
            print("🎉 Deployment completed successfully!")
            print("=" * 60)

            # Print deployment info
            app_config = self.config["azure"]["app_service"]
            print(
                f"\n🌐 Application URL: https://{app_config['name']}.azurewebsites.net"
            )
            print(
                f"📊 API Documentation: https://{app_config['name']}.azurewebsites.net/docs"
            )
            print(
                f"🔍 Health Check: https://{app_config['name']}.azurewebsites.net/api/health"
            )

            print("\nNext steps:")
            print(
                "1. Monitor application: python scripts/monitoring/performance_monitor.py"
            )
            print("2. Seed sample data: python scripts/data/seed_sample_data.py")
            print(
                "3. Run test workflows: python examples/sample_workflows/test_supply_chain.py"
            )
        else:
            print("\n" + "=" * 60)
            print("❌ Deployment failed!")
            print("=" * 60)

        return success


def main():
    parser = argparse.ArgumentParser(
        description="Deploy AeroTurbine Solutions to Azure"
    )
    parser.add_argument(
        "--target",
        choices=["appservice", "aks"],
        default="appservice",
        help="Deployment target (appservice or aks)",
    )
    parser.add_argument(
        "--config",
        default="config/azure_config.yaml",
        help="Path to configuration file",
    )
    parser.add_argument(
        "--skip-tests", action="store_true", help="Skip deployment tests"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Show deployment plan without executing"
    )

    args = parser.parse_args()

    # Check requirements
    required_tools = ["az", "docker"]
    if args.target == "aks":
        required_tools.append("kubectl")

    for tool in required_tools:
        try:
            subprocess.run([tool, "--version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            print(f"❌ Required tool not found: {tool}")
            sys.exit(1)

    if args.dry_run:
        print("🚀 Deployment Plan (Dry Run)")
        print("=" * 40)
        print(f"Target: {args.target}")
        print("Steps:")
        print("1. Build Docker image")
        if args.target == "aks":
            print("2. Push to Azure Container Registry")
            print("3. Deploy to Azure Kubernetes Service")
        else:
            print("2. Deploy to Azure App Service")
        print("4. Run database migrations")
        if not args.skip_tests:
            print("5. Test deployment")
        print("6. Save deployment log")
        return

    deployer = AzureDeployer(args.config)

    # Modify config for skip tests
    if args.skip_tests:
        deployer.test_deployment = lambda: True

    deployer.run_full_deployment(args.target)


if __name__ == "__main__":
    main()
