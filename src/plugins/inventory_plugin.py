"""
Inventory Plugin for Semantic Kernel.
Provides tools for inventory management and stock checking.
"""

import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function

from ..data_models.bom_model import BOMComponent
from ..data_models.inventory_model import InventoryItem, StockLevel, Warehouse


class InventoryPlugin:
    """
    Plugin for inventory management operations.
    Integrates with inventory APIs and databases.
    """

    def __init__(self, kernel: Kernel = None):
        """Initialize Inventory Plugin."""
        self.kernel = kernel
        self.logger = logging.getLogger(__name__)

        # Mock data for demonstration
        # In production, this would connect to actual inventory systems
        self._mock_inventory = self._create_mock_inventory()
        self._mock_warehouses = self._create_mock_warehouses()

    def _create_mock_inventory(self) -> Dict[str, InventoryItem]:
        """Create mock inventory data for demonstration."""
        return {
            "INV_001": InventoryItem(
                id="INV_001",
                sku="BLD-T450-001",
                part_number="T450-BLADE-001",
                description="Turbine Blade, Titanium Alloy",
                manufacturer="AeroMetals Inc.",
                stock=StockLevel(
                    quantity_on_hand=150,
                    quantity_reserved=25,
                    minimum_stock_level=20,
                    reorder_point=30,
                ),
                warehouse_id="WH_001",
                warehouse_code="WH-NYC",
                unit_cost=Decimal("1250.50"),
                category="component",
                quality_grade="aerospace_grade",
                last_receipt_date=datetime.utcnow() - timedelta(days=15),
            ),
            "INV_002": InventoryItem(
                id="INV_002",
                sku="DSK-T450-002",
                part_number="T450-DISC-002",
                description="Turbine Disc, Nickel Superalloy",
                manufacturer="HighTemp Components",
                stock=StockLevel(
                    quantity_on_hand=45,
                    quantity_reserved=10,
                    minimum_stock_level=10,
                    reorder_point=15,
                ),
                warehouse_id="WH_001",
                warehouse_code="WH-NYC",
                unit_cost=Decimal("3250.75"),
                category="component",
                quality_grade="aerospace_grade",
                last_receipt_date=datetime.utcnow() - timedelta(days=30),
            ),
            "INV_003": InventoryItem(
                id="INV_003",
                sku="BOL-AE8-003",
                part_number="AE8-BOLT-003",
                description="High-Strength Bolt, Grade 8",
                manufacturer="FastenRight Corp",
                stock=StockLevel(
                    quantity_on_hand=2500,
                    quantity_reserved=500,
                    minimum_stock_level=1000,
                    reorder_point=1500,
                ),
                warehouse_id="WH_002",
                warehouse_code="WH-LAX",
                unit_cost=Decimal("8.25"),
                category="fastener",
                quality_grade="aerospace_grade",
            ),
            "INV_004": InventoryItem(
                id="INV_004",
                sku="SNS-HT4-004",
                part_number="HT4-SENSOR-004",
                description="High-Temperature Sensor",
                manufacturer="Precision Electronics",
                stock=StockLevel(
                    quantity_on_hand=85,
                    quantity_reserved=15,
                    minimum_stock_level=25,
                    reorder_point=40,
                ),
                warehouse_id="WH_001",
                warehouse_code="WH-NYC",
                unit_cost=Decimal("450.00"),
                category="electronic",
                quality_grade="aerospace_grade",
            ),
        }

    def _create_mock_warehouses(self) -> Dict[str, Warehouse]:
        """Create mock warehouse data."""
        return {
            "WH_001": Warehouse(
                id="WH_001",
                code="WH-NYC",
                name="New York Central Warehouse",
                location="New York, NY",
                storage_capacity=Decimal("50000"),
                temperature_controlled=True,
            ),
            "WH_002": Warehouse(
                id="WH_002",
                code="WH-LAX",
                name="Los Angeles Distribution Center",
                location="Los Angeles, CA",
                storage_capacity=Decimal("75000"),
                hazardous_material_allowed=True,
            ),
        }

    @kernel_function(
        name="check_inventory_stock",
        description="Check current stock levels for inventory items",
    )
    async def check_inventory_stock(
        self, part_numbers: List[str], warehouse_codes: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Check stock levels for given part numbers.

        Args:
            part_numbers: List of part numbers to check
            warehouse_codes: Optional list of warehouse codes to filter by

        Returns:
            Dictionary with inventory status for each part
        """
        self.logger.info(f"Checking inventory stock for parts: {part_numbers}")

        results = {}
        for part_number in part_numbers:
            # Find inventory items matching part number
            matching_items = []
            for item in self._mock_inventory.values():
                if item.part_number == part_number:
                    # Filter by warehouse if specified
                    if warehouse_codes and item.warehouse_code not in warehouse_codes:
                        continue
                    matching_items.append(item)

            if matching_items:
                # Create summary for each matching item
                item_summaries = []
                for item in matching_items:
                    item_summary = {
                        "inventory_id": item.id,
                        "sku": item.sku,
                        "warehouse": item.warehouse_code,
                        "quantity_on_hand": item.stock.quantity_on_hand,
                        "quantity_available": item.stock.available_for_use,
                        "quantity_reserved": item.stock.quantity_reserved,
                        "unit_cost": float(item.unit_cost),
                        "needs_reorder": item.stock.needs_reorder,
                        "below_safety_stock": item.stock.below_safety_stock,
                        "location": f"{item.zone}-{item.aisle or ''}-{item.shelf or ''}-{item.bin or ''}",
                    }
                    item_summaries.append(item_summary)

                results[part_number] = {
                    "found": True,
                    "total_available": sum(
                        item.stock.available_for_use for item in matching_items
                    ),
                    "items": item_summaries,
                }
            else:
                results[part_number] = {
                    "found": False,
                    "message": f"No inventory found for part number: {part_number}",
                }

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "results": results,
            "total_parts_checked": len(part_numbers),
            "parts_with_stock": sum(
                1 for r in results.values() if r.get("found", False)
            ),
        }

    @kernel_function(
        name="check_bom_availability",
        description="Check inventory availability for all components in a BOM",
    )
    async def check_bom_availability(
        self, bom_components: List[Dict[str, Any]], required_quantity: int = 1
    ) -> Dict[str, Any]:
        """
        Check if all components in a BOM are available in inventory.

        Args:
            bom_components: List of BOM components
            required_quantity: Quantity of the final product to produce

        Returns:
            Availability analysis with shortages and alternatives
        """
        self.logger.info(
            f"Checking BOM availability for {len(bom_components)} components"
        )

        analysis = {
            "components": [],
            "total_components": len(bom_components),
            "fully_available": 0,
            "partially_available": 0,
            "not_available": 0,
            "total_shortage_cost": 0.0,
            "critical_shortages": [],
        }

        for comp_data in bom_components:
            # Convert to BOMComponent if needed
            if isinstance(comp_data, dict):
                component = BOMComponent(**comp_data)
            else:
                component = comp_data

            # Calculate required quantity
            required_qty = component.quantity * required_quantity

            # Check inventory
            inventory_check = await self.check_inventory_stock([component.part_number])
            inventory_result = inventory_check["results"].get(component.part_number, {})

            component_analysis = {
                "part_number": component.part_number,
                "description": component.description,
                "required_quantity": required_qty,
                "available_quantity": 0,
                "shortage_quantity": required_qty,
                "unit_price": float(component.unit_price),
                "shortage_cost": 0.0,
                "status": "not_found",
                "inventory_items": [],
                "alternative_sources": [],
            }

            if inventory_result.get("found", False):
                total_available = inventory_result["total_available"]
                component_analysis["available_quantity"] = total_available
                component_analysis["inventory_items"] = inventory_result["items"]

                if total_available >= required_qty:
                    component_analysis["status"] = "fully_available"
                    component_analysis["shortage_quantity"] = 0
                    analysis["fully_available"] += 1
                else:
                    component_analysis["status"] = "partially_available"
                    component_analysis["shortage_quantity"] = (
                        required_qty - total_available
                    )
                    component_analysis["shortage_cost"] = float(
                        component.unit_price
                        * Decimal(str(component_analysis["shortage_quantity"]))
                    )
                    analysis["partially_available"] += 1

                    # Check for critical components
                    if component.criticality >= 4:
                        analysis["critical_shortages"].append(
                            {
                                "part_number": component.part_number,
                                "shortage": component_analysis["shortage_quantity"],
                                "criticality": component.criticality,
                            }
                        )

                    analysis["total_shortage_cost"] += component_analysis[
                        "shortage_cost"
                    ]

                    # Check for alternative parts
                    if component.alternative_part_numbers:
                        alt_check = await self.check_inventory_stock(
                            component.alternative_part_numbers
                        )
                        for alt_part in component.alternative_part_numbers:
                            alt_result = alt_check["results"].get(alt_part, {})
                            if alt_result.get("found", False):
                                component_analysis["alternative_sources"].append(
                                    {
                                        "alternative_part": alt_part,
                                        "available_quantity": alt_result[
                                            "total_available"
                                        ],
                                    }
                                )
            else:
                component_analysis["status"] = "not_found"
                component_analysis["shortage_quantity"] = required_qty
                component_analysis["shortage_cost"] = float(
                    component.unit_price * Decimal(str(required_qty))
                )
                analysis["not_available"] += 1
                analysis["total_shortage_cost"] += component_analysis["shortage_cost"]

                # Check for critical components
                if component.criticality >= 4:
                    analysis["critical_shortages"].append(
                        {
                            "part_number": component.part_number,
                            "shortage": required_qty,
                            "criticality": component.criticality,
                            "message": "Part not found in inventory",
                        }
                    )

            analysis["components"].append(component_analysis)

        # Calculate overall availability percentage
        analysis["availability_percentage"] = (
            (analysis["fully_available"] + analysis["partially_available"] * 0.5)
            / analysis["total_components"]
            * 100
            if analysis["total_components"] > 0
            else 0
        )

        return analysis

    @kernel_function(
        name="reserve_inventory",
        description="Reserve inventory items for production or orders",
    )
    async def reserve_inventory(
        self, reservations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Reserve inventory items.

        Args:
            reservations: List of reservation requests with part_number and quantity

        Returns:
            Reservation results
        """
        self.logger.info(f"Processing {len(reservations)} inventory reservations")

        results = []
        successful = 0
        failed = 0
        partial_count = 0

        for reservation in reservations:
            part_number = reservation.get("part_number")
            quantity = reservation.get("quantity", 1)
            warehouse_code = reservation.get("warehouse_code")

            if not part_number or quantity <= 0:
                results.append(
                    {
                        "part_number": part_number,
                        "status": "failed",
                        "message": "Invalid reservation request",
                    }
                )
                failed += 1
                continue

            # Find matching inventory items
            matching_items = []
            for item in self._mock_inventory.values():
                if item.part_number == part_number:
                    if warehouse_code and item.warehouse_code != warehouse_code:
                        continue
                    matching_items.append(item)

            if not matching_items:
                results.append(
                    {
                        "part_number": part_number,
                        "status": "failed",
                        "message": f"No inventory found for part: {part_number}",
                    }
                )
                failed += 1
                continue

            # Try to reserve from available items
            remaining_qty = quantity
            reserved_items = []

            for item in matching_items:
                if remaining_qty <= 0:
                    break

                available = item.stock.available_for_use
                to_reserve = min(available, remaining_qty)

                if to_reserve > 0:
                    if item.reserve(to_reserve):
                        reserved_items.append(
                            {
                                "inventory_id": item.id,
                                "warehouse": item.warehouse_code,
                                "quantity_reserved": to_reserve,
                            }
                        )
                        remaining_qty -= to_reserve

            if remaining_qty == 0:
                results.append(
                    {
                        "part_number": part_number,
                        "status": "success",
                        "total_reserved": quantity,
                        "reserved_items": reserved_items,
                        "message": f"Successfully reserved {quantity} units",
                    }
                )
                successful += 1
            else:
                results.append(
                    {
                        "part_number": part_number,
                        "status": "partial",
                        "total_reserved": quantity - remaining_qty,
                        "reserved_items": reserved_items,
                        "shortage": remaining_qty,
                        "message": f"Could only reserve {quantity - remaining_qty} of {quantity} units",
                    }
                )
                partial_count += 1

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_reservations": len(reservations),
            "successful": successful,
            "failed": failed,
            "partial": partial_count,
            "results": results,
        }

    @kernel_function(
        name="get_low_stock_items",
        description="Get items that are below reorder point or safety stock",
    )
    async def get_low_stock_items(
        self, threshold: str = "reorder_point", category: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get inventory items with low stock levels.

        Args:
            threshold: 'reorder_point' or 'safety_stock'
            category: Optional category filter

        Returns:
            List of low stock items
        """
        self.logger.info(f"Getting low stock items with threshold: {threshold}")

        low_stock_items = []

        for item in self._mock_inventory.values():
            # Apply category filter
            if category and item.category != category:
                continue

            if threshold == "reorder_point" and item.stock.needs_reorder:
                low_stock_items.append(item)
            elif threshold == "safety_stock" and item.stock.below_safety_stock:
                low_stock_items.append(item)

        # Sort by criticality (you might want to add a criticality field to InventoryItem)
        low_stock_items.sort(key=lambda x: x.stock.available_for_use)

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "threshold": threshold,
            "category": category,
            "total_items": len(low_stock_items),
            "items": [item.to_dict() for item in low_stock_items],
        }

    @kernel_function(
        name="simulate_inventory_receipt",
        description="Simulate receiving inventory items (for testing/demo)",
    )
    async def simulate_inventory_receipt(
        self,
        part_number: str,
        quantity: int,
        unit_cost: Decimal,
        warehouse_code: str = "WH-NYC",
    ) -> Dict[str, Any]:
        """
        Simulate receiving inventory for demonstration purposes.

        Args:
            part_number: Part number to receive
            quantity: Quantity to receive
            unit_cost: Cost per unit
            warehouse_code: Warehouse code

        Returns:
            Receipt confirmation
        """
        self.logger.info(
            f"Simulating receipt of {quantity} {part_number} at {unit_cost}"
        )

        # Find or create inventory item
        item = None
        for inv_item in self._mock_inventory.values():
            if (
                inv_item.part_number == part_number
                and inv_item.warehouse_code == warehouse_code
            ):
                item = inv_item
                break

        if not item:
            # Create new inventory item
            item_id = f"INV_{len(self._mock_inventory) + 1:03d}"
            # Resolve a warehouse_id from known warehouses by code, fallback to code
            warehouse_id_value = warehouse_code
            for wh in self._mock_warehouses.values():
                if wh.code == warehouse_code:
                    warehouse_id_value = wh.id
                    break
            item = InventoryItem(
                id=item_id,
                sku=f"DEMO-{part_number}",
                part_number=part_number,
                description=f"Demo item for {part_number}",
                warehouse_id=warehouse_id_value,
                warehouse_code=warehouse_code,
                unit_cost=unit_cost,
            )
            self._mock_inventory[item_id] = item

        # Receive the inventory
        item.receive(quantity, unit_cost)

        return {
            "status": "success",
            "message": f"Received {quantity} units of {part_number}",
            "inventory_item": item.to_dict(),
            "new_stock_level": {
                "quantity_on_hand": item.stock.quantity_on_hand,
                "quantity_available": item.stock.available_for_use,
            },
        }
