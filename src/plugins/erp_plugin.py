"""
ERP Plugin for Semantic Kernel.
Provides integration with enterprise resource planning systems.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function

from ..data_models.bom_model import BOM
from ..data_models.po_model import POItem, POStatus, PurchaseOrder


class ERPPlugin:
    """
    Plugin for ERP system integration.
    Handles purchase orders, material requirements planning, and system synchronization.
    """

    def __init__(self, kernel: Kernel = None):
        """Initialize ERP Plugin."""
        self.kernel = kernel
        self.logger = logging.getLogger(__name__)

        # Mock ERP data for demonstration
        self._mock_purchase_orders = self._create_mock_purchase_orders()
        self._mock_production_orders = self._create_mock_production_orders()
        self._erp_sync_status = {
            "last_sync": datetime.utcnow() - timedelta(hours=1),
            "status": "connected",
            "sync_frequency_minutes": 15,
        }

    def _create_mock_purchase_orders(self) -> Dict[str, PurchaseOrder]:
        """Create mock purchase order data."""
        return {
            "PO_001": PurchaseOrder(
                id="PO_001",
                po_number="PO-2024-001",
                supplier_id="SUP_001",
                supplier_code="AMT-001",
                supplier_name="AeroMetals Inc.",
                buyer_id="BUYER_001",
                buyer_name="John Smith",
                status=POStatus.APPROVED,
                priority="high",
                items=[
                    POItem(
                        line_number=1,
                        part_number="T450-BLADE-001",
                        description="Turbine Blade, Titanium Alloy",
                        quantity_ordered=100,
                        unit_price=Decimal("1250.50"),
                        requested_delivery_date=datetime.utcnow() + timedelta(days=30),
                    )
                ],
                total_amount=Decimal("125050.00"),
                grand_total=Decimal("125050.00"),
            ),
            "PO_002": PurchaseOrder(
                id="PO_002",
                po_number="PO-2024-002",
                supplier_id="SUP_002",
                supplier_code="HTC-002",
                supplier_name="HighTemp Components",
                buyer_id="BUYER_002",
                buyer_name="Jane Doe",
                status=POStatus.PARTIALLY_RECEIVED,
                items=[
                    POItem(
                        line_number=1,
                        part_number="T450-DISC-002",
                        description="Turbine Disc, Nickel Superalloy",
                        quantity_ordered=50,
                        quantity_received=25,
                        unit_price=Decimal("3250.75"),
                        requested_delivery_date=datetime.utcnow() + timedelta(days=15),
                    )
                ],
                total_amount=Decimal("162537.50"),
                grand_total=Decimal("162537.50"),
            ),
        }

    def _create_mock_production_orders(self) -> Dict[str, Dict[str, Any]]:
        """Create mock production order data."""
        return {
            "PROD_001": {
                "id": "PROD_001",
                "order_number": "PROD-2024-001",
                "product_code": "T450-TURBINE",
                "product_name": "T450 Turbine Assembly",
                "quantity": 10,
                "start_date": datetime.utcnow() - timedelta(days=5),
                "due_date": datetime.utcnow() + timedelta(days=25),
                "status": "in_progress",
                "bom_id": "BOM_001",
                "work_center": "Assembly Line 3",
            },
            "PROD_002": {
                "id": "PROD_002",
                "order_number": "PROD-2024-002",
                "product_code": "T450-TURBINE",
                "product_name": "T450 Turbine Assembly",
                "quantity": 5,
                "start_date": datetime.utcnow() + timedelta(days=10),
                "due_date": datetime.utcnow() + timedelta(days=40),
                "status": "planned",
                "bom_id": "BOM_001",
                "work_center": "Assembly Line 3",
            },
        }

    @kernel_function(
        name="create_purchase_order",
        description="Create a new purchase order in the ERP system",
    )
    async def create_purchase_order(self, po_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new purchase order in the ERP system.

        Args:
            po_data: Purchase order data

        Returns:
            Created purchase order with ERP reference
        """
        self.logger.info(
            f"Creating purchase order for supplier: {po_data.get('supplier_name')}"
        )

        try:
            # Generate PO number
            po_number = (
                f"PO-{datetime.utcnow().year}-{len(self._mock_purchase_orders) + 1:03d}"
            )

            # Create PO object
            po = PurchaseOrder(
                po_number=po_number,
                supplier_id=po_data.get("supplier_id", ""),
                supplier_code=po_data.get("supplier_code", ""),
                supplier_name=po_data.get("supplier_name", ""),
                buyer_id=po_data.get("buyer_id", "SYSTEM"),
                buyer_name=po_data.get("buyer_name", "AI Agent"),
                status=POStatus.DRAFT,
                priority=po_data.get("priority", "medium"),
            )

            # Add items
            for item_data in po_data.get("items", []):
                po_item = POItem(
                    line_number=item_data.get("line_number", len(po.items) + 1),
                    part_number=item_data.get("part_number"),
                    description=item_data.get("description", ""),
                    quantity_ordered=item_data.get("quantity", 1),
                    unit_price=Decimal(str(item_data.get("unit_price", 0))),
                    requested_delivery_date=item_data.get("requested_delivery_date"),
                )
                po.add_item(po_item)

            # Calculate totals
            po.calculate_totals()

            # Generate ID and store
            po_id = f"PO_{len(self._mock_purchase_orders) + 1:03d}"
            po.id = po_id
            self._mock_purchase_orders[po_id] = po

            # Simulate ERP integration delay
            await asyncio.sleep(0.5)

            return {
                "status": "success",
                "message": "Purchase order created successfully",
                "purchase_order": po.to_summary_dict(),
                "erp_references": {
                    "po_number": po.po_number,
                    "erp_id": po_id,
                    "created_at": po.created_at.isoformat(),
                    "next_steps": [
                        "Submit for approval",
                        "Send to supplier",
                        "Update inventory planning",
                    ],
                },
            }

        except Exception as e:
            self.logger.error(f"Failed to create purchase order: {e}")
            return {
                "status": "error",
                "message": f"Failed to create purchase order: {str(e)}",
            }

    @kernel_function(
        name="get_purchase_order_status", description="Get status of purchase orders"
    )
    async def get_purchase_order_status(
        self,
        po_numbers: Optional[List[str]] = None,
        status_filter: Optional[str] = None,
        date_range: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Get status of purchase orders.

        Args:
            po_numbers: Optional list of PO numbers to filter
            status_filter: Optional status filter
            date_range: Optional date range filter

        Returns:
            Purchase order status information
        """
        self.logger.info(
            f"Getting purchase order status for {len(po_numbers or []) or 'all'} POs"
        )

        filtered_pos = []

        for po in self._mock_purchase_orders.values():
            # Apply filters
            if po_numbers and po.po_number not in po_numbers:
                continue

            if status_filter and po.status.value != status_filter:
                continue

            if date_range:
                start_date = datetime.fromisoformat(
                    date_range.get("start", "1900-01-01")
                )
                end_date = datetime.fromisoformat(date_range.get("end", "2100-01-01"))
                # Ensure timezone-aware comparisons
                if start_date.tzinfo is None:
                    start_date = start_date.replace(tzinfo=timezone.utc)
                if end_date.tzinfo is None:
                    end_date = end_date.replace(tzinfo=timezone.utc)

                if not (start_date <= po.order_date <= end_date):
                    continue

            filtered_pos.append(po)

        # Sort by order date (newest first)
        filtered_pos.sort(key=lambda x: x.order_date, reverse=True)

        # Calculate statistics
        status_counts = {}
        total_value = Decimal("0.00")

        for po in filtered_pos:
            status_counts[po.status.value] = status_counts.get(po.status.value, 0) + 1
            total_value += po.grand_total

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_purchase_orders": len(filtered_pos),
            "total_value": float(total_value),
            "status_counts": status_counts,
            "purchase_orders": [po.to_summary_dict() for po in filtered_pos],
            "alerts": self._generate_po_alerts(filtered_pos),
        }

    def _generate_po_alerts(
        self, purchase_orders: List[PurchaseOrder]
    ) -> List[Dict[str, Any]]:
        """Generate alerts for purchase orders."""
        alerts = []

        for po in purchase_orders:
            # Check for overdue POs
            if po.is_overdue:
                alerts.append(
                    {
                        "type": "overdue",
                        "severity": "high",
                        "po_number": po.po_number,
                        "supplier": po.supplier_name,
                        "message": f"PO {po.po_number} is overdue",
                        "details": f"Expected delivery: {po.expected_delivery_date}",
                    }
                )

            # Check for critical shortages
            for item in po.items:
                if item.quantity_outstanding > 0 and item.is_overdue:
                    alerts.append(
                        {
                            "type": "item_overdue",
                            "severity": "medium",
                            "po_number": po.po_number,
                            "part_number": item.part_number,
                            "message": f"Item {item.part_number} on PO {po.po_number} is overdue",
                            "details": f"Outstanding: {item.quantity_outstanding} units",
                        }
                    )

            # Check for approval delays
            if po.status == POStatus.PENDING_APPROVAL:
                days_pending = (datetime.utcnow() - po.created_at).days
                if days_pending > 3:
                    alerts.append(
                        {
                            "type": "approval_delay",
                            "severity": "medium",
                            "po_number": po.po_number,
                            "message": f"PO {po.po_number} has been pending approval for {days_pending} days",
                            "details": f"Created: {po.created_at.date()}",
                        }
                    )

        return alerts

    @kernel_function(
        name="calculate_material_requirements",
        description="Calculate material requirements based on production plan",
    )
    async def calculate_material_requirements(
        self, production_plan: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculate material requirements for production plan.

        Args:
            production_plan: Production plan with products and quantities

        Returns:
            Material requirements analysis
        """
        self.logger.info("Calculating material requirements for production plan")

        # This would typically integrate with MRP (Material Requirements Planning) system
        requirements = {"raw_materials": {}, "components": {}, "sub_assemblies": {}}

        total_requirements = []

        for product in production_plan.get("products", []):
            product_code = product.get("product_code")
            quantity = product.get("quantity", 1)
            bom_id = product.get("bom_id")

            # Get BOM for product (would come from BOM system)
            bom = await self._get_bom_for_product(product_code, bom_id)
            if not bom:
                self.logger.warning(f"No BOM found for product {product_code}")
                continue

            # Calculate requirements for each component
            for component in bom.components:
                required_qty = component.quantity * quantity

                # Add to requirements
                comp_key = component.part_number
                if comp_key not in requirements["components"]:
                    requirements["components"][comp_key] = {
                        "part_number": component.part_number,
                        "description": component.description,
                        "total_required": 0,
                        "unit_of_measure": component.unit_of_measure,
                        "unit_price": float(component.unit_price),
                        "sources": [],
                    }

                requirements["components"][comp_key]["total_required"] += required_qty

                # Track requirement source
                requirements["components"][comp_key]["sources"].append(
                    {
                        "product": product_code,
                        "quantity": quantity,
                        "component_quantity_per_unit": component.quantity,
                        "total_for_product": required_qty,
                    }
                )

                # Add to total requirements list
                total_requirements.append(
                    {
                        "part_number": component.part_number,
                        "description": component.description,
                        "quantity_required": required_qty,
                        "unit_price": float(component.unit_price),
                        "total_cost": float(
                            component.unit_price * Decimal(str(required_qty))
                        ),
                        "product_source": product_code,
                    }
                )

        # Calculate totals
        total_components = len(requirements["components"])
        total_quantity = sum(r["quantity_required"] for r in total_requirements)
        total_cost = sum(r["total_cost"] for r in total_requirements)

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "production_plan": production_plan,
            "requirements_summary": {
                "total_components": total_components,
                "total_quantity": total_quantity,
                "estimated_total_cost": total_cost,
                "components_by_category": self._categorize_requirements(
                    requirements["components"]
                ),
            },
            "detailed_requirements": requirements,
            "total_requirements": total_requirements,
            "recommendations": self._generate_mrp_recommendations(
                requirements, total_requirements
            ),
        }

    async def _get_bom_for_product(
        self, product_code: str, bom_id: Optional[str] = None
    ) -> Optional[BOM]:
        """Get BOM for a product (mock implementation)."""
        # In real system, this would query BOM database
        from ..data_models.bom_model import BOM, BOMComponent, ComponentType

        if product_code == "T450-TURBINE":
            return BOM(
                bom_number="BOM-001",
                product_name="T450 Turbine Assembly",
                product_code="T450-TURBINE",
                components=[
                    BOMComponent(
                        part_number="T450-BLADE-001",
                        description="Turbine Blade, Titanium Alloy",
                        component_type=ComponentType.BLADE,
                        quantity=24,
                        unit_price=Decimal("1250.50"),
                    ),
                    BOMComponent(
                        part_number="T450-DISC-002",
                        description="Turbine Disc, Nickel Superalloy",
                        component_type=ComponentType.DISC,
                        quantity=1,
                        unit_price=Decimal("3250.75"),
                    ),
                    BOMComponent(
                        part_number="AE8-BOLT-003",
                        description="High-Strength Bolt, Grade 8",
                        component_type=ComponentType.FASTENER,
                        quantity=120,
                        unit_price=Decimal("8.25"),
                    ),
                ],
            )

        return None

    def _categorize_requirements(self, requirements: Dict[str, Any]) -> Dict[str, int]:
        """Categorize requirements by type."""
        # Simplified categorization
        categories = {
            "blades": 0,
            "discs": 0,
            "fasteners": 0,
            "electronics": 0,
            "other": 0,
        }

        for comp in requirements.values():
            desc = comp["description"].lower()
            if "blade" in desc:
                categories["blades"] += 1
            elif "disc" in desc:
                categories["discs"] += 1
            elif "bolt" in desc or "fastener" in desc:
                categories["fasteners"] += 1
            elif "sensor" in desc or "electronic" in desc:
                categories["electronics"] += 1
            else:
                categories["other"] += 1

        return categories

    def _generate_mrp_recommendations(
        self, requirements: Dict[str, Any], total_requirements: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate MRP recommendations."""
        recommendations = []

        # Check for high-value components
        high_value_items = [r for r in total_requirements if r["total_cost"] > 10000]
        if high_value_items:
            recommendations.append(
                f"Consider staggered ordering for {len(high_value_items)} high-value components"
            )

        # Check for common components
        common_components = {}
        for req in total_requirements:
            part = req["part_number"]
            common_components[part] = (
                common_components.get(part, 0) + req["quantity_required"]
            )

        bulk_items = [p for p, q in common_components.items() if q > 1000]
        if bulk_items:
            recommendations.append(
                f"Bulk purchasing opportunity for {len(bulk_items)} high-volume components"
            )

        # Check lead times
        recommendations.append(
            "Review lead times and plan procurement schedule accordingly"
        )
        recommendations.append("Consider safety stock for critical components")

        return recommendations

    @kernel_function(
        name="sync_erp_data", description="Synchronize data with ERP system"
    )
    async def sync_erp_data(
        self, data_type: str = "all", force_refresh: bool = False
    ) -> Dict[str, Any]:
        """
        Synchronize data with ERP system.

        Args:
            data_type: Type of data to sync (all, inventory, orders, suppliers)
            force_refresh: Force full refresh

        Returns:
            Sync results and status
        """
        self.logger.info(f"Syncing ERP data for: {data_type}")

        # Simulate sync process
        sync_start = datetime.utcnow()

        # Determine what to sync
        sync_tasks = []
        if data_type in ["all", "inventory"]:
            sync_tasks.append("inventory_levels")
        if data_type in ["all", "orders"]:
            sync_tasks.append("purchase_orders")
            sync_tasks.append("production_orders")
        if data_type in ["all", "suppliers"]:
            sync_tasks.append("supplier_data")

        # Simulate sync operations
        sync_results = {}
        for task in sync_tasks:
            try:
                # Simulate API call
                await asyncio.sleep(0.3)

                sync_results[task] = {
                    "status": "success",
                    "records_updated": 25 if force_refresh else 5,
                    "duration_ms": 300,
                }
            except Exception as e:
                sync_results[task] = {
                    "status": "error",
                    "error": str(e),
                    "duration_ms": 300,
                }

        # Update sync status
        self._erp_sync_status = {
            "last_sync": datetime.utcnow(),
            "status": "connected",
            "sync_frequency_minutes": 15,
            "last_sync_duration": (datetime.utcnow() - sync_start).total_seconds(),
        }

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "sync_start": sync_start.isoformat(),
            "sync_duration_seconds": (datetime.utcnow() - sync_start).total_seconds(),
            "data_type": data_type,
            "force_refresh": force_refresh,
            "sync_results": sync_results,
            "erp_connection": self._erp_sync_status,
            "next_sync": (datetime.utcnow() + timedelta(minutes=15)).isoformat(),
        }

    @kernel_function(
        name="get_erp_health", description="Get ERP system health and connection status"
    )
    async def get_erp_health(self) -> Dict[str, Any]:
        """
        Get ERP system health and connection status.

        Returns:
            ERP health status
        """
        self.logger.info("Checking ERP system health")

        # Simulate health check
        health_status = {
            "erp_system": "SAP S/4HANA",  # Example ERP system
            "connection_status": "connected",
            "response_time_ms": 125,
            "last_successful_sync": self._erp_sync_status["last_sync"].isoformat(),
            "uptime_percentage": 99.8,
            "active_users": 42,
            "system_load": "normal",
        }

        # Check for issues
        issues = []
        time_since_sync = (
            datetime.utcnow() - self._erp_sync_status["last_sync"]
        ).total_seconds() / 60

        if time_since_sync > 30:  # More than 30 minutes since last sync
            issues.append(
                {
                    "severity": "warning",
                    "message": "ERP sync delayed",
                    "details": f"Last sync was {time_since_sync:.1f} minutes ago",
                }
            )

        # Check connection
        if self._erp_sync_status["status"] != "connected":
            issues.append(
                {
                    "severity": "critical",
                    "message": "ERP connection lost",
                    "details": f"Status: {self._erp_sync_status['status']}",
                }
            )

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "health_status": health_status,
            "issues": issues,
            "recommendations": [
                "Schedule regular maintenance windows",
                "Monitor API response times",
                "Implement connection retry logic",
            ],
        }
