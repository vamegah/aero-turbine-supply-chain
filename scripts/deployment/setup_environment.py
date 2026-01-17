#!/usr/bin/env python3
"""
Azure Environment Setup Script for AeroTurbine Solutions
Creates and configures all required Azure resources
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict

import yaml

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))


class AzureEnvironmentSetup:
    def __init__(self, config_file: str = "config/azure_config.yaml"):
        self.config_file = config_file
        self.config = self._load_config()
        self.env_vars = {}

    def _load_config(self) -> Dict:
        """Load configuration from YAML file"""
        config_path = Path(__file__).parent.parent.parent / self.config_file
        with open(config_path, "r") as f:
            return yaml.safe_load(f)

    def setup_resource_group(self) -> bool:
        """Create Azure Resource Group"""
        print("📦 Creating Azure Resource Group...")

        rg_name = self.config["azure"]["resource_group"]["name"]
        location = self.config["azure"]["resource_group"]["location"]

        cmd = [
            "az",
            "group",
            "create",
            "--name",
            rg_name,
            "--location",
            location,
            "--tags",
            f'Project=AeroTurbine Environment={self.config["environment"]}',
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            rg_info = json.loads(result.stdout)
            print(f"✅ Resource Group created: {rg_info['id']}")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to create resource group: {e.stderr}")
            return False

    def setup_openai_service(self) -> bool:
        """Create Azure OpenAI Service"""
        print("🧠 Setting up Azure OpenAI Service...")

        openai_config = self.config["azure"]["openai"]
        rg_name = self.config["azure"]["resource_group"]["name"]

        # Check if service already exists
        check_cmd = [
            "az",
            "cognitiveservices",
            "account",
            "list",
            "--resource-group",
            rg_name,
            "--query",
            f"[?name=='{openai_config['name']}']",
            "--output",
            "json",
        ]

        try:
            existing = subprocess.run(check_cmd, capture_output=True, text=True)
            if json.loads(existing.stdout):
                print(f"⚠️ OpenAI service {openai_config['name']} already exists")
                return True
        except Exception:
            pass

        # Create new service
        cmd = [
            "az",
            "cognitiveservices",
            "account",
            "create",
            "--name",
            openai_config["name"],
            "--resource-group",
            rg_name,
            "--location",
            self.config["azure"]["resource_group"]["location"],
            "--kind",
            "OpenAI",
            "--sku",
            openai_config["sku"],
            "--custom-domain",
            openai_config["name"],
            "--yes",
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            service_info = json.loads(result.stdout)

            # Get keys
            key_cmd = [
                "az",
                "cognitiveservices",
                "account",
                "keys",
                "list",
                "--name",
                openai_config["name"],
                "--resource-group",
                rg_name,
            ]
            keys = subprocess.run(key_cmd, capture_output=True, text=True, check=True)
            key_info = json.loads(keys.stdout)

            self.env_vars["AZURE_OPENAI_ENDPOINT"] = service_info["properties"][
                "endpoint"
            ]
            self.env_vars["AZURE_OPENAI_KEY"] = key_info["key1"]
            print("✅ Azure OpenAI Service configured")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to create OpenAI service: {e.stderr}")
            return False

    def setup_cosmos_db(self) -> bool:
        """Create Azure Cosmos DB for supply chain data"""
        print("🗄️ Setting up Azure Cosmos DB...")

        cosmos_config = self.config["azure"]["cosmos_db"]
        rg_name = self.config["azure"]["resource_group"]["name"]

        # Create Cosmos DB account
        cmd = [
            "az",
            "cosmosdb",
            "create",
            "--name",
            cosmos_config["account_name"],
            "--resource-group",
            rg_name,
            "--locations",
            f"regionName={self.config['azure']['resource_group']['location']} failoverPriority=0 isZoneRedundant=False",
            "--default-consistency-level",
            "Session",
            "--enable-free-tier",
            "true" if cosmos_config.get("free_tier", False) else "false",
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            _account_info = json.loads(result.stdout)

            # Create database
            db_cmd = [
                "az",
                "cosmosdb",
                "sql",
                "database",
                "create",
                "--account-name",
                cosmos_config["account_name"],
                "--resource-group",
                rg_name,
                "--name",
                cosmos_config["database_name"],
            ]
            subprocess.run(db_cmd, capture_output=True, text=True, check=True)

            # Create containers for each data type
            containers = [
                "boms",
                "inventory",
                "suppliers",
                "purchase_orders",
                "workflow_logs",
            ]
            for container in containers:
                container_cmd = [
                    "az",
                    "cosmosdb",
                    "sql",
                    "container",
                    "create",
                    "--account-name",
                    cosmos_config["account_name"],
                    "--resource-group",
                    rg_name,
                    "--database-name",
                    cosmos_config["database_name"],
                    "--name",
                    container,
                    "--partition-key-path",
                    f"/{container}_partition_key",
                    "--throughput",
                    "400",
                ]
                subprocess.run(container_cmd, capture_output=True, text=True)

            # Get connection string
            key_cmd = [
                "az",
                "cosmosdb",
                "keys",
                "list",
                "--name",
                cosmos_config["account_name"],
                "--resource-group",
                rg_name,
                "--type",
                "connection-strings",
            ]
            keys = subprocess.run(key_cmd, capture_output=True, text=True, check=True)
            key_info = json.loads(keys.stdout)

            self.env_vars["COSMOS_DB_CONNECTION_STRING"] = key_info[
                "connectionStrings"
            ][0]["connectionString"]
            self.env_vars["COSMOS_DB_DATABASE_NAME"] = cosmos_config["database_name"]

            print("✅ Azure Cosmos DB configured")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to create Cosmos DB: {e.stderr}")
            return False

    def setup_key_vault(self) -> bool:
        """Create Azure Key Vault for secrets management"""
        print("🔐 Setting up Azure Key Vault...")

        kv_config = self.config["azure"]["key_vault"]
        rg_name = self.config["azure"]["resource_group"]["name"]

        # Create Key Vault
        cmd = [
            "az",
            "keyvault",
            "create",
            "--name",
            kv_config["name"],
            "--resource-group",
            rg_name,
            "--location",
            self.config["azure"]["resource_group"]["location"],
            "--enabled-for-deployment",
            "true",
            "--enabled-for-disk-encryption",
            "true",
            "--enabled-for-template-deployment",
            "true",
            "--sku",
            "standard",
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            _kv_info = json.loads(result.stdout)

            # Store secrets from env_vars
            for key, value in self.env_vars.items():
                if value:
                    secret_cmd = [
                        "az",
                        "keyvault",
                        "secret",
                        "set",
                        "--vault-name",
                        kv_config["name"],
                        "--name",
                        key,
                        "--value",
                        value,
                    ]
                    subprocess.run(secret_cmd, capture_output=True, text=True)

            self.env_vars["KEY_VAULT_NAME"] = kv_config["name"]
            print("✅ Azure Key Vault configured")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to create Key Vault: {e.stderr}")
            return False

    def setup_app_service(self) -> bool:
        """Create Azure App Service for API deployment"""
        print("🚀 Setting up Azure App Service...")

        app_config = self.config["azure"]["app_service"]
        rg_name = self.config["azure"]["resource_group"]["name"]

        # Create App Service Plan
        plan_cmd = [
            "az",
            "appservice",
            "plan",
            "create",
            "--name",
            app_config["plan_name"],
            "--resource-group",
            rg_name,
            "--location",
            self.config["azure"]["resource_group"]["location"],
            "--sku",
            app_config["sku"],
            "--is-linux",
            "true",
        ]

        try:
            # Create plan
            subprocess.run(plan_cmd, capture_output=True, text=True, check=True)

            # Create Web App
            app_cmd = [
                "az",
                "webapp",
                "create",
                "--name",
                app_config["name"],
                "--resource-group",
                rg_name,
                "--plan",
                app_config["plan_name"],
                "--runtime",
                "PYTHON:3.11",
                "--deployment-source-url",
                self.config["deployment"]["repository_url"],
            ]
            subprocess.run(app_cmd, capture_output=True, text=True, check=True)

            # Configure environment variables
            for key, value in self.env_vars.items():
                if value:
                    env_cmd = [
                        "az",
                        "webapp",
                        "config",
                        "appsettings",
                        "set",
                        "--name",
                        app_config["name"],
                        "--resource-group",
                        rg_name,
                        "--settings",
                        f"{key}={value}",
                    ]
                    subprocess.run(env_cmd, capture_output=True, text=True)

            # Enable managed identity
            identity_cmd = [
                "az",
                "webapp",
                "identity",
                "assign",
                "--name",
                app_config["name"],
                "--resource-group",
                rg_name,
            ]
            identity_result = subprocess.run(
                identity_cmd, capture_output=True, text=True, check=True
            )
            identity_info = json.loads(identity_result.stdout)

            # Grant Key Vault access to managed identity
            kv_config = self.config["azure"]["key_vault"]
            kv_access_cmd = [
                "az",
                "keyvault",
                "set-policy",
                "--name",
                kv_config["name"],
                "--object-id",
                identity_info["principalId"],
                "--secret-permissions",
                "get",
                "list",
            ]
            subprocess.run(kv_access_cmd, capture_output=True, text=True)

            print(
                f"✅ App Service created: https://{app_config['name']}.azurewebsites.net"
            )
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to create App Service: {e.stderr}")
            return False

    def generate_env_file(self) -> None:
        """Generate .env file with all configured values"""
        print("📝 Generating environment file...")

        env_template = """
# Azure Configuration
AZURE_OPENAI_ENDPOINT={azure_openai_endpoint}
AZURE_OPENAI_KEY={azure_openai_key}
AZURE_OPENAI_DEPLOYMENT_NAME={openai_deployment}

# Cosmos DB Configuration
COSMOS_DB_CONNECTION_STRING={cosmos_connection_string}
COSMOS_DB_DATABASE_NAME={cosmos_database}

# Key Vault Configuration
KEY_VAULT_NAME={key_vault_name}
USE_KEY_VAULT=true

# Application Configuration
ENVIRONMENT={environment}
LOG_LEVEL=INFO
API_VERSION=v1

# Workflow Configuration
MAX_CONCURRENT_WORKFLOWS=10
WORKFLOW_TIMEOUT_SECONDS=300
DEFAULT_MODEL=gpt-4
""".format(
            azure_openai_endpoint=self.env_vars.get("AZURE_OPENAI_ENDPOINT", ""),
            azure_openai_key=self.env_vars.get("AZURE_OPENAI_KEY", ""),
            openai_deployment=self.config["azure"]["openai"]["deployment_name"],
            cosmos_connection_string=self.env_vars.get(
                "COSMOS_DB_CONNECTION_STRING", ""
            ),
            cosmos_database=self.env_vars.get("COSMOS_DB_DATABASE_NAME", ""),
            key_vault_name=self.env_vars.get("KEY_VAULT_NAME", ""),
            environment=self.config["environment"],
        )

        env_path = Path(__file__).parent.parent.parent / ".env"
        with open(env_path, "w") as f:
            f.write(env_template)

        print(f"✅ Environment file generated: {env_path}")

    def run_full_setup(self) -> bool:
        """Execute full environment setup"""
        print("=" * 60)
        print("🏗️  AeroTurbine Solutions - Azure Environment Setup")
        print("=" * 60)

        steps = [
            ("Resource Group", self.setup_resource_group),
            ("OpenAI Service", self.setup_openai_service),
            ("Cosmos DB", self.setup_cosmos_db),
            ("Key Vault", self.setup_key_vault),
            ("App Service", self.setup_app_service),
        ]

        success = True
        for step_name, step_func in steps:
            print(f"\n🔧 Step: {step_name}")
            if not step_func():
                success = False
                print(f"❌ {step_name} setup failed")
                break

        if success:
            self.generate_env_file()
            print("\n" + "=" * 60)
            print("🎉 Environment setup completed successfully!")
            print("=" * 60)
            print("\nNext steps:")
            print("1. Review the generated .env file")
            print("2. Run: python scripts/deployment/deploy_to_azure.py")
            print("3. Test deployment: python scripts/monitoring/health_check.py")
        else:
            print("\n" + "=" * 60)
            print("❌ Environment setup failed!")
            print("=" * 60)

        return success


def main():
    parser = argparse.ArgumentParser(
        description="Setup Azure environment for AeroTurbine Solutions"
    )
    parser.add_argument(
        "--config",
        default="config/azure_config.yaml",
        help="Path to configuration file",
    )
    parser.add_argument(
        "--skip-resources",
        nargs="+",
        help="Skip specific resources (openai, cosmos, keyvault, appservice)",
    )

    args = parser.parse_args()

    # Check Azure CLI login
    try:
        subprocess.run(["az", "account", "show"], capture_output=True, check=True)
    except subprocess.CalledProcessError:
        print("❌ Please login to Azure CLI first: az login")
        sys.exit(1)

    setup = AzureEnvironmentSetup(args.config)
    setup.run_full_setup()


if __name__ == "__main__":
    main()
