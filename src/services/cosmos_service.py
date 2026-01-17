"""
Azure Cosmos DB service for AeroTurbine Supply Chain System.
Handles data persistence for agents, workflows, and supply chain data.
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

from azure.cosmos import PartitionKey
from azure.cosmos.aio import CosmosClient as AsyncCosmosClient
from azure.cosmos.exceptions import CosmosResourceNotFoundError

from ..config.settings import settings
from ..data_models.schemas import (
    BOM,
    AgentContext,
    AgentResponse,
    PurchaseOrder,
    WorkflowStatus,
)


class CosmosDBService:
    """Service for interacting with Azure Cosmos DB."""

    def __init__(self):
        """Initialize Cosmos DB service."""
        self.logger = logging.getLogger(__name__)
        self.client: Optional[AsyncCosmosClient] = None
        self.database = None
        self.containers: Dict[str, Any] = {}

        # Container definitions
        self.container_configs = {
            "workflows": {
                "partition_key": PartitionKey(path="/workflow_id"),
                "indexing_policy": {
                    "automatic": True,
                    "indexing_mode": "consistent",
                    "included_paths": [{"path": "/*"}],
                    "excluded_paths": [
                        {"path": "/created_at/?"},
                        {"path": "/updated_at/?"},
                    ],
                },
            },
            "agents": {
                "partition_key": PartitionKey(path="/agent_type"),
                "indexing_policy": {
                    "automatic": True,
                    "indexing_mode": "consistent",
                    "included_paths": [
                        {"path": "/agent_type/?"},
                        {"path": "/timestamp/?"},
                    ],
                },
            },
            "boms": {
                "partition_key": PartitionKey(path="/product_name"),
                "indexing_policy": {
                    "automatic": True,
                    "indexing_mode": "consistent",
                    "included_paths": [
                        {"path": "/product_name/?"},
                        {"path": "/created_at/?"},
                        {"path": "/version/?"},
                    ],
                },
            },
            "inventory": {
                "partition_key": PartitionKey(path="/part_number"),
                "indexing_policy": {
                    "automatic": True,
                    "indexing_mode": "consistent",
                    "included_paths": [
                        {"path": "/part_number/?"},
                        {"path": "/location/?"},
                        {"path": "/current_stock/?"},
                    ],
                },
            },
            "suppliers": {
                "partition_key": PartitionKey(path="/supplier_id"),
                "indexing_policy": {
                    "automatic": True,
                    "indexing_mode": "consistent",
                    "included_paths": [
                        {"path": "/supplier_id/?"},
                        {"path": "/score/?"},
                        {"path": "/active_contract/?"},
                    ],
                },
            },
            "purchase_orders": {
                "partition_key": PartitionKey(path="/po_number"),
                "indexing_policy": {
                    "automatic": True,
                    "indexing_mode": "consistent",
                    "included_paths": [
                        {"path": "/po_number/?"},
                        {"path": "/supplier_id/?"},
                        {"path": "/status/?"},
                        {"path": "/created_at/?"},
                    ],
                },
            },
        }

    async def initialize(self) -> None:
        """Initialize Cosmos DB connection and create containers if needed."""
        if self.client is not None:
            return

        try:
            # Initialize async client - use COSMOS_ENDPOINT/KEY or AZURE_AI_FOUNDRY_ENDPOINT/KEY
            cosmos_endpoint = (
                settings.COSMOS_ENDPOINT or settings.AZURE_AI_FOUNDRY_ENDPOINT
            )
            cosmos_key = settings.COSMOS_KEY or settings.AZURE_AI_FOUNDRY_API_KEY

            if not cosmos_endpoint or not cosmos_key:
                raise ValueError(
                    "Cosmos DB credentials not configured. Set COSMOS_ENDPOINT and COSMOS_KEY "
                    "or AZURE_AI_FOUNDRY_ENDPOINT and AZURE_AI_FOUNDRY_API_KEY"
                )

            self.client = AsyncCosmosClient(url=cosmos_endpoint, credential=cosmos_key)

            # Create or get database
            database_name = "AeroTurbineSupplyChain"
            self.database = await self.client.create_database_if_not_exists(
                id=database_name
            )

            self.logger.info(f"Connected to Cosmos DB database: {database_name}")

            # Create containers
            for container_name, config in self.container_configs.items():
                container = await self.database.create_container_if_not_exists(
                    id=container_name,
                    partition_key=config["partition_key"],
                    indexing_policy=config.get("indexing_policy"),
                )
                self.containers[container_name] = container
                self.logger.debug(f"Container ready: {container_name}")

            self.logger.info("All Cosmos DB containers initialized successfully")

        except Exception as e:
            self.logger.error(f"Failed to initialize Cosmos DB: {str(e)}")
            raise

    async def close(self) -> None:
        """Close Cosmos DB connection."""
        if self.client:
            await self.client.close()
            self.client = None
            self.logger.info("Cosmos DB connection closed")

    # Workflow Operations
    async def save_workflow_context(self, context: AgentContext) -> str:
        """Save workflow context to Cosmos DB."""
        await self.initialize()

        try:
            container = self.containers["workflows"]

            # Convert context to dict
            context_dict = context.model_dump()
            context_dict["id"] = str(context.workflow_id)
            context_dict["workflow_id"] = str(
                context.workflow_id
            )  # Ensure string for partition key

            # Save to Cosmos DB
            response = await container.upsert_item(context_dict)

            self.logger.debug(f"Workflow context saved: {context.workflow_id}")
            return response["id"]

        except Exception as e:
            self.logger.error(f"Failed to save workflow context: {str(e)}")
            raise

    async def get_workflow_context(
        self, workflow_id: Union[str, UUID]
    ) -> Optional[AgentContext]:
        """Retrieve workflow context from Cosmos DB."""
        await self.initialize()

        try:
            container = self.containers["workflows"]

            # Convert UUID to string if needed
            workflow_id_str = (
                str(workflow_id) if isinstance(workflow_id, UUID) else workflow_id
            )

            # Get item from Cosmos DB
            item = await container.read_item(
                item=workflow_id_str, partition_key=workflow_id_str
            )

            # Convert back to AgentContext
            context = AgentContext.from_dict(item)

            self.logger.debug(f"Workflow context retrieved: {workflow_id_str}")
            return context

        except CosmosResourceNotFoundError:
            self.logger.warning(f"Workflow context not found: {workflow_id}")
            return None
        except Exception as e:
            self.logger.error(f"Failed to get workflow context: {str(e)}")
            raise

    async def update_workflow_status(
        self,
        workflow_id: Union[str, UUID],
        status: WorkflowStatus,
        result: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Update workflow status in Cosmos DB."""
        await self.initialize()

        try:
            container = self.containers["workflows"]

            workflow_id_str = (
                str(workflow_id) if isinstance(workflow_id, UUID) else workflow_id
            )

            # Get existing context
            item = await container.read_item(
                item=workflow_id_str, partition_key=workflow_id_str
            )

            # Update fields
            item["status"] = status.value
            from datetime import timezone

            item["updated_at"] = datetime.now(timezone.utc).isoformat()

            if result:
                item["final_result"] = result

            # Save updated item
            await container.upsert_item(item)

            self.logger.info(
                f"Workflow status updated: {workflow_id_str} -> {status.value}"
            )
            return True

        except Exception as e:
            self.logger.error(f"Failed to update workflow status: {str(e)}")
            return False

    # Agent Response Operations
    async def save_agent_response(self, response: AgentResponse) -> str:
        """Save agent response to Cosmos DB."""
        await self.initialize()

        try:
            container = self.containers["agents"]

            # Convert response to dict
            response_dict = response.model_dump()
            response_dict["id"] = str(response.request_id)
            response_dict["timestamp"] = response.timestamp.isoformat()

            # Save to Cosmos DB
            result = await container.create_item(response_dict)

            self.logger.debug(f"Agent response saved: {response.request_id}")
            return result["id"]

        except Exception as e:
            self.logger.error(f"Failed to save agent response: {str(e)}")
            raise

    async def get_agent_responses(
        self, agent_type: Optional[str] = None, limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get agent responses with optional filtering."""
        await self.initialize()

        try:
            container = self.containers["agents"]

            # Build query
            query = "SELECT * FROM c"
            parameters = []

            if agent_type:
                query += " WHERE c.agent_type = @agent_type"
                parameters.append({"name": "@agent_type", "value": agent_type})

            query += " ORDER BY c.timestamp DESC"

            # Execute query
            items = []
            async for item in container.query_items(
                query=query, parameters=parameters, max_item_count=limit
            ):
                items.append(item)

            self.logger.debug(f"Retrieved {len(items)} agent responses")
            return items

        except Exception as e:
            self.logger.error(f"Failed to get agent responses: {str(e)}")
            raise

    # BOM Operations
    async def save_bom(self, bom: BOM) -> str:
        """Save BOM to Cosmos DB."""
        await self.initialize()

        try:
            container = self.containers["boms"]

            # Convert BOM to dict
            bom_dict = bom.model_dump()
            bom_dict["id"] = str(bom.bom_id)
            bom_dict["created_at"] = bom.created_at.isoformat()

            # Save to Cosmos DB
            result = await container.upsert_item(bom_dict)

            self.logger.info(f"BOM saved: {bom.product_name} (ID: {bom.bom_id})")
            return result["id"]

        except Exception as e:
            self.logger.error(f"Failed to save BOM: {str(e)}")
            raise

    async def get_bom(self, bom_id: Union[str, UUID]) -> Optional[BOM]:
        """Get BOM by ID."""
        await self.initialize()

        try:
            container = self.containers["boms"]

            bom_id_str = str(bom_id) if isinstance(bom_id, UUID) else bom_id

            # Query by bom_id (not partition key, so we need to query)
            query = "SELECT * FROM c WHERE c.bom_id = @bom_id"
            parameters = [{"name": "@bom_id", "value": bom_id_str}]

            items = []
            async for item in container.query_items(query=query, parameters=parameters):
                items.append(item)

            if not items:
                return None

            # Convert back to BOM
            return BOM(**items[0])

        except Exception as e:
            self.logger.error(f"Failed to get BOM: {str(e)}")
            raise

    async def get_boms_by_product(self, product_name: str) -> List[BOM]:
        """Get all BOMs for a product."""
        await self.initialize()

        try:
            container = self.containers["boms"]

            # Query by product name (partition key)
            items = []
            async for item in container.read_all_items(partition_key=product_name):
                items.append(BOM(**item))

            self.logger.debug(
                f"Retrieved {len(items)} BOMs for product: {product_name}"
            )
            return items

        except Exception as e:
            self.logger.error(f"Failed to get BOMs by product: {str(e)}")
            raise

    # Purchase Order Operations
    async def save_purchase_order(self, po: PurchaseOrder) -> str:
        """Save purchase order to Cosmos DB."""
        await self.initialize()

        try:
            container = self.containers["purchase_orders"]

            # Convert PO to dict
            po_dict = po.model_dump()
            po_dict["id"] = po.po_number
            po_dict["created_at"] = po.created_at.isoformat()
            po_dict["delivery_date"] = po.delivery_date.isoformat()

            # Save to Cosmos DB
            result = await container.upsert_item(po_dict)

            self.logger.info(f"Purchase order saved: {po.po_number}")
            return result["id"]

        except Exception as e:
            self.logger.error(f"Failed to save purchase order: {str(e)}")
            raise

    async def get_purchase_order(self, po_number: str) -> Optional[PurchaseOrder]:
        """Get purchase order by number."""
        await self.initialize()

        try:
            container = self.containers["purchase_orders"]

            # Read item (po_number is partition key)
            item = await container.read_item(item=po_number, partition_key=po_number)

            # Convert back to PurchaseOrder
            return PurchaseOrder(**item)

        except CosmosResourceNotFoundError:
            self.logger.warning(f"Purchase order not found: {po_number}")
            return None
        except Exception as e:
            self.logger.error(f"Failed to get purchase order: {str(e)}")
            raise

    async def get_purchase_orders_by_status(self, status: str) -> List[PurchaseOrder]:
        """Get purchase orders by status."""
        await self.initialize()

        try:
            container = self.containers["purchase_orders"]

            query = (
                "SELECT * FROM c WHERE c.status = @status ORDER BY c.created_at DESC"
            )
            parameters = [{"name": "@status", "value": status}]

            items = []
            async for item in container.query_items(query=query, parameters=parameters):
                items.append(PurchaseOrder(**item))

            self.logger.debug(
                f"Retrieved {len(items)} purchase orders with status: {status}"
            )
            return items

        except Exception as e:
            self.logger.error(f"Failed to get purchase orders by status: {str(e)}")
            raise

    # Inventory Operations
    async def update_inventory_item(
        self, part_number: str, stock_change: int, location: Optional[str] = None
    ) -> bool:
        """Update inventory item stock level."""
        await self.initialize()

        try:
            container = self.containers["inventory"]

            # Try to get existing item
            try:
                item = await container.read_item(
                    item=part_number, partition_key=part_number
                )

                # Update stock
                item["current_stock"] = max(0, item["current_stock"] + stock_change)
                from datetime import timezone

                item["last_updated"] = datetime.now(timezone.utc).isoformat()

                if location:
                    item["location"] = location

                await container.upsert_item(item)

                self.logger.info(
                    f"Inventory updated: {part_number} - "
                    f"Stock change: {stock_change}, New stock: {item['current_stock']}"
                )

            except CosmosResourceNotFoundError:
                # Create new inventory item
                new_item = {
                    "id": part_number,
                    "part_number": part_number,
                    "current_stock": max(0, stock_change),
                    "min_stock_level": 10,
                    "max_stock_level": 100,
                    "location": location or "Main Warehouse",
                    "lead_time_days": 7,
                    "unit_cost": 0.0,
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                }

                await container.create_item(new_item)
                self.logger.info(f"New inventory item created: {part_number}")

            return True

        except Exception as e:
            self.logger.error(f"Failed to update inventory: {str(e)}")
            return False

    async def get_inventory_item(self, part_number: str) -> Optional[Dict[str, Any]]:
        """Get inventory item by part number."""
        await self.initialize()

        try:
            container = self.containers["inventory"]

            item = await container.read_item(
                item=part_number, partition_key=part_number
            )

            return item

        except CosmosResourceNotFoundError:
            return None
        except Exception as e:
            self.logger.error(f"Failed to get inventory item: {str(e)}")
            raise

    # Supplier Operations
    async def save_supplier(self, supplier_data: Dict[str, Any]) -> str:
        """Save supplier to Cosmos DB."""
        await self.initialize()

        try:
            container = self.containers["suppliers"]

            # Ensure required fields
            supplier_data["id"] = supplier_data.get("supplier_id")
            if "supplier_id" not in supplier_data:
                raise ValueError("Supplier data must contain 'supplier_id'")

            # Save to Cosmos DB
            result = await container.upsert_item(supplier_data)

            self.logger.info(f"Supplier saved: {supplier_data['supplier_id']}")
            return result["id"]

        except Exception as e:
            self.logger.error(f"Failed to save supplier: {str(e)}")
            raise

    async def get_supplier(self, supplier_id: str) -> Optional[Dict[str, Any]]:
        """Get supplier by ID."""
        await self.initialize()

        try:
            container = self.containers["suppliers"]

            item = await container.read_item(
                item=supplier_id, partition_key=supplier_id
            )

            return item

        except CosmosResourceNotFoundError:
            return None
        except Exception as e:
            self.logger.error(f"Failed to get supplier: {str(e)}")
            raise

    async def query_items(
        self,
        container_name: str,
        query: str,
        parameters: Optional[List[Dict[str, Any]]] = None,
        max_item_count: int = 100,
    ) -> List[Dict[str, Any]]:
        """Execute custom query on a container."""
        await self.initialize()

        try:
            container = self.containers.get(container_name)
            if not container:
                raise ValueError(f"Container not found: {container_name}")

            items = []
            async for item in container.query_items(
                query=query, parameters=parameters or [], max_item_count=max_item_count
            ):
                items.append(item)

            return items

        except Exception as e:
            self.logger.error(f"Query failed: {str(e)}")
            raise

    async def get_metrics(self) -> Dict[str, Any]:
        """Get database metrics."""
        await self.initialize()

        try:
            metrics = {"containers": {}, "total_items": 0}

            # Get container stats
            for container_name, container in self.containers.items():
                query = "SELECT VALUE COUNT(1) FROM c"
                count_result = []
                async for item in container.query_items(query=query):
                    count_result.append(item)

                item_count = count_result[0] if count_result else 0

                metrics["containers"][container_name] = {
                    "item_count": item_count,
                    "partition_key": str(container._properties["partitionKey"]),
                }

                metrics["total_items"] += item_count

            return metrics

        except Exception as e:
            self.logger.error(f"Failed to get metrics: {str(e)}")
            raise


# Singleton instance
cosmos_service = CosmosDBService()
