# src/agents/inventory_agent.py
"""
Inventory Agent implementing Parallelization pattern.
Manages real-time inventory tracking and optimization with concurrent operations.
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from random import random
from typing import Any, Dict, List, Optional

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function

from ..data_models.inventory_model import (
    StockLevel,
    Warehouse,
)
from .base_agent import AgentConfig, BaseAgent

logger = logging.getLogger(__name__)


class InventoryCheckType(Enum):
    """Types of inventory checks."""

    STOCK_LEVEL = "stock_level"
    AVAILABILITY = "availability"
    LOCATION = "location"
    QUALITY = "quality"
    EXPIRY = "expiry"


@dataclass
class InventoryQuery:
    """Inventory query parameters."""

    item_ids: List[str]
    warehouse_ids: Optional[List[str]] = None
    check_types: List[InventoryCheckType] = None
    priority: str = "medium"

    def __post_init__(self):
        if self.check_types is None:
            self.check_types = [InventoryCheckType.STOCK_LEVEL]


class InventoryAgent(BaseAgent):
    """
    Inventory Management Agent specialized in real-time inventory operations.
    Implements the Parallelization pattern for concurrent inventory checks.
    """

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        kernel: Optional[Kernel] = None,
        inventory_source: Optional[Any] = None,
        **kwargs,
    ):
        super().__init__(config, kernel, **kwargs)

        # Inventory data source (would be connected to ERP/WMS in production)
        self.inventory_source = inventory_source

        # Warehouse configuration
        self.warehouses = self._load_warehouse_config()

        # Cache for frequently accessed items
        self.inventory_cache: Dict[str, Dict] = {}
        self.cache_ttl = 300  # 5 minutes

        # Optimization parameters
        self.reorder_points = self._load_reorder_points()
        self.safety_stock_levels = self._load_safety_stock()

        # Parallel execution settings
        self.max_concurrent_checks = 10
        self.batch_size = 5

        logger.info(
            f"InventoryAgent initialized with {len(self.warehouses)} warehouses"
        )

    def _load_warehouse_config(self) -> Dict[str, Warehouse]:
        """Load warehouse configuration."""
        # Use fields compatible with src.data_models.inventory_model.Warehouse
        return {
            "WH-001": Warehouse(
                code="WH-001",
                name="Main Aerospace Warehouse",
                location="Springfield, OH",
                storage_capacity=10000,
                temperature_controlled=True,
                hazardous_material_allowed=False,
                is_active=True,
                zones=["A", "B", "C"],
            ),
            "WH-002": Warehouse(
                code="WH-002",
                name="West Coast Distribution",
                location="Los Angeles, CA",
                storage_capacity=8000,
                temperature_controlled=False,
                hazardous_material_allowed=False,
                is_active=True,
                zones=["A", "B"],
            ),
            "WH-003": Warehouse(
                code="WH-003",
                name="Special Materials Storage",
                location="Houston, TX",
                storage_capacity=5000,
                temperature_controlled=True,
                hazardous_material_allowed=True,
                is_active=True,
                zones=["A", "B", "C", "D"],
            ),
        }

    def _load_reorder_points(self) -> Dict[str, int]:
        """
        Load reorder points for items.

        Returns:
            Dict mapping item IDs to their reorder points.
        """
        reorder_points = {}

        # Try to load from inventory source if available
        if self.inventory_source and hasattr(
            self.inventory_source, "get_reorder_points"
        ):
            try:
                source_reorder_points = self.inventory_source.get_reorder_points()
                if isinstance(source_reorder_points, dict):
                    reorder_points.update(source_reorder_points)
                    _msg = (
                        f"Loaded {len(source_reorder_points)} reorder points from "
                        "inventory source"
                    )
                    logger.info(_msg)
            except Exception as e:
                logger.warning(
                    f"Failed to load reorder points from inventory_source: {e}"
                )

        # Load default reorder points for aerospace components
        default_reorder_points = {
            # High-performance alloys
            "IN-718": 100,  # Inconel 718 - turbine components
            "TI-6AL-4V": 150,  # Titanium 6Al-4V - aerospace structures
            "HA-230": 80,  # Haynes 230 - high-temp applications
            "RENE-41": 75,  # Rene 41 - turbine blades
            "WASPALOY": 90,  # Waspaloy - turbine discs
            # Fasteners and hardware
            "AERO-BOLT-001": 500,  # Aerospace bolts
            "AERO-NUT-001": 600,  # Aerospace nuts
            "RIVET-TI-001": 1000,  # Titanium rivets
            "WASHER-SS-001": 800,  # Stainless steel washers
            # Coatings and treatments
            "CERAMIC-COAT": 50,  # Ceramic coating material
            "THERMAL-BARRIER": 40,  # Thermal barrier coating
            "CORROSION-PROT": 60,  # Corrosion protection
            # Electronics and sensors
            "SENSOR-TEMP-001": 30,  # Temperature sensors
            "SENSOR-VIBE-001": 25,  # Vibration sensors
            "CONTROL-UNIT-001": 15,  # Control units
            # Seals and gaskets
            "GASKET-HT-001": 200,  # High-temp gaskets
            "O-RING-VITON": 300,  # Viton O-rings
            "SEAL-KIT-001": 50,  # Seal kits
        }

        # Merge defaults with any loaded values (source values take precedence)
        for item_id, reorder_point in default_reorder_points.items():
            if item_id not in reorder_points:
                reorder_points[item_id] = reorder_point

        # Apply config overrides if available
        if hasattr(self.config, "reorder_points") and isinstance(
            self.config.reorder_points, dict
        ):
            config_overrides = self.config.reorder_points
            reorder_points.update(config_overrides)
            logger.info(
                f"Applied {len(config_overrides)} reorder point overrides from config"
            )

        logger.info(f"Loaded {len(reorder_points)} reorder points in total")

        return reorder_points

    def _load_safety_stock(self) -> Dict[str, int]:
        """
        Load safety stock levels for items.

        Safety stock is the buffer inventory maintained to mitigate risk of stockouts
        due to uncertainties in supply and demand.

        Returns:
            Dict mapping item IDs to their safety stock levels.
        """
        safety_stock = {}

        # Try to load from inventory source if available
        if self.inventory_source and hasattr(
            self.inventory_source, "get_safety_stock_levels"
        ):
            try:
                source_safety_stock = self.inventory_source.get_safety_stock_levels()
                if isinstance(source_safety_stock, dict):
                    safety_stock.update(source_safety_stock)
                    _msg = (
                        f"Loaded {len(source_safety_stock)} safety stock levels from "
                        "inventory source"
                    )
                    logger.info(_msg)
            except Exception as e:
                logger.warning(
                    f"Failed to load safety stock levels from inventory_source: {e}"
                )

        # Load default safety stock levels for aerospace components
        # Safety stock is typically set at 50% of reorder point as a buffer
        default_safety_stock = {
            # High-performance alloys (50% of reorder point)
            "IN-718": 50,  # Inconel 718
            "TI-6AL-4V": 75,  # Titanium 6Al-4V
            "HA-230": 40,  # Haynes 230
            "RENE-41": 38,  # Rene 41
            "WASPALOY": 45,  # Waspaloy
            # Fasteners and hardware (higher safety stock due to high usage)
            "AERO-BOLT-001": 250,  # Aerospace bolts
            "AERO-NUT-001": 300,  # Aerospace nuts
            "RIVET-TI-001": 500,  # Titanium rivets
            "WASHER-SS-001": 400,  # Stainless steel washers
            # Coatings and treatments (lower safety stock, longer lead times)
            "CERAMIC-COAT": 25,  # Ceramic coating material
            "THERMAL-BARRIER": 20,  # Thermal barrier coating
            "CORROSION-PROT": 30,  # Corrosion protection
            # Electronics and sensors (critical items, moderate safety stock)
            "SENSOR-TEMP-001": 15,  # Temperature sensors
            "SENSOR-VIBE-001": 13,  # Vibration sensors
            "CONTROL-UNIT-001": 8,  # Control units
            # Seals and gaskets (high usage, higher safety stock)
            "GASKET-HT-001": 100,  # High-temp gaskets
            "O-RING-VITON": 150,  # Viton O-rings
            "SEAL-KIT-001": 25,  # Seal kits
        }

        # Merge defaults with any loaded values (source values take precedence)
        for item_id, safety_level in default_safety_stock.items():
            if item_id not in safety_stock:
                safety_stock[item_id] = safety_level

        # Apply config overrides if available
        if hasattr(self.config, "safety_stock_levels") and isinstance(
            self.config.safety_stock_levels, dict
        ):
            config_overrides = self.config.safety_stock_levels
            safety_stock.update(config_overrides)
            logger.info(
                f"Applied {len(config_overrides)} safety stock overrides from config"
            )

        # Calculate safety stock for items with reorder points but
        # no explicit safety stock
        # Use a default formula: safety_stock = reorder_point * 0.5
        for item_id, reorder_point in self.reorder_points.items():
            if item_id not in safety_stock:
                calculated_safety_stock = int(reorder_point * 0.5)
                safety_stock[item_id] = calculated_safety_stock
                _dbg = (
                    f"Calculated safety stock for {item_id}: {calculated_safety_stock} "
                    "(50% of reorder point)"
                )
                logger.debug(_dbg)

        logger.info(f"Loaded {len(safety_stock)} safety stock levels in total")

        return safety_stock

    async def _execute_internal(self, task: str, **kwargs) -> Dict[str, Any]:
        """
        Execute inventory management tasks using parallelization.

        Args:
            task: Inventory task
            **kwargs: Additional parameters

        Returns:
            Inventory operation result
        """
        if task.startswith("check_inventory"):
            return await self._check_inventory(**kwargs)
        elif task.startswith("update_inventory"):
            return await self._update_inventory(**kwargs)
        elif task.startswith("optimize_inventory"):
            return await self._optimize_inventory(**kwargs)
        elif task.startswith("forecast_demand"):
            return await self._forecast_demand(**kwargs)
        elif task.startswith("generate_reorder"):
            return await self._generate_reorder_recommendations(**kwargs)
        else:
            return await self._handle_custom_inventory_task(task, **kwargs)

    # Public compatibility wrappers expected by unit tests
    async def check_inventory(self, components: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Public wrapper that accepts a list of component dicts and
        performs an inventory check.
        """
        # If an inventory plugin is configured, prefer calling it
        # directly (tests patch this)
        try:
            if hasattr(self, "inventory_plugin") and self.inventory_plugin:
                # Call plugin; tests set inventory_plugin.check_stock as AsyncMock
                plugin_result = await self.inventory_plugin.check_stock(components)

                # Build shortages and recommendations in a simple way for unit tests
                shortages = []
                recommendations = []

                items = (
                    plugin_result.get("items", [])
                    if isinstance(plugin_result, dict)
                    else []
                )
                for comp in components:
                    cid = comp.get("component_id") or comp.get("item_id")
                    qty_needed = comp.get("quantity", 1)
                    # Find matching item
                    match = next(
                        (i for i in items if i.get("component_id") == cid), None
                    )
                    available = match.get("quantity_available") if match else 0
                    if available < qty_needed:
                        shortages.append(
                            {
                                "component_id": cid,
                                "deficit": qty_needed - (available or 0),
                            }
                        )
                        recommendations.append(
                            {"component_id": cid, "action": "reorder"}
                        )

                return {
                    "inventory_status": plugin_result,
                    "shortages": shortages,
                    "recommendations": recommendations,
                    "status": "success",
                }

        except Exception as e:
            logger.error(f"Error during inventory plugin check: {e}")

        # Fallback to internal check implementation
        item_ids = [c.get("component_id") or c.get("item_id") for c in components]
        internal_result = await self._check_inventory(item_ids=item_ids)

        # Normalize to expected compatibility shape with a top-level `status` key
        if internal_result.get("success"):
            return {"status": "success", "inventory_status": internal_result}
        else:
            # Provide error shape expected by callers/tests
            return {
                "status": "error",
                "error": internal_result.get("error", "inventory check failed"),
                "inventory_status": internal_result,
            }

    async def reserve_items(
        self, items: List[Dict[str, Any]], order_id: str = None
    ) -> Dict[str, Any]:
        """Reserve items using the configured inventory plugin (if available)."""
        try:
            if hasattr(self, "inventory_plugin") and self.inventory_plugin:
                return await self.inventory_plugin.reserve_items(
                    items=items, order_id=order_id
                )
            else:
                return {"success": False, "error": "No inventory plugin configured"}
        except Exception as e:
            logger.error(f"Failed to reserve items: {e}")
            return {"success": False, "error": str(e)}

    def _calculate_lead_time(self, inventory_status: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate lead time summary from inventory status dict.

        Returns max lead time and critical path (components with the max lead time).
        """
        items = inventory_status.get("items", [])
        max_lead = 0
        critical = []
        for item in items:
            lt = item.get("lead_time_days", 0)
            if lt > max_lead:
                max_lead = lt
                critical = [item.get("component_id")]
            elif lt == max_lead:
                critical.append(item.get("component_id"))

        return {"max_lead_time_days": max_lead, "critical_path": critical}

    async def check_multiple_batches(
        self, component_batches: List[List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        """Run inventory checks for multiple batches in parallel and return results."""
        tasks = [self.check_inventory(batch) for batch in component_batches]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        return results

    async def _check_inventory(self, **kwargs) -> Dict[str, Any]:
        """
        Check inventory for one or more items using parallel execution.

        Args:
            item_id: Single item ID (for backward compatibility)
            item_ids: List of item IDs
            warehouse_ids: List of warehouse IDs to check
            check_type: Type of check (stock_level, availability, etc.)
            quantity_needed: Quantity needed for availability check

        Returns:
            Inventory check results
        """
        # Parse parameters
        if "item_ids" in kwargs:
            item_ids = kwargs["item_ids"]
        elif "item_id" in kwargs:
            item_ids = [kwargs["item_id"]]
        else:
            return {"success": False, "error": "No item IDs provided"}

        warehouse_ids = kwargs.get("warehouse_ids")
        check_type = kwargs.get("check_type", "stock_level")
        quantity_needed = kwargs.get("quantity_needed", 1)

        # Create inventory query
        query = InventoryQuery(
            item_ids=item_ids,
            warehouse_ids=warehouse_ids,
            check_types=[InventoryCheckType(check_type)],
            priority=kwargs.get("priority", "medium"),
        )

        # Execute parallel check
        if len(item_ids) > 1:
            return await self._execute_parallel_inventory_check(query, quantity_needed)
        else:
            return await self._execute_single_inventory_check(
                item_ids[0], query, quantity_needed
            )

    async def _execute_parallel_inventory_check(
        self, query: InventoryQuery, quantity_needed: int = 1
    ) -> Dict[str, Any]:
        """
        Execute inventory check for multiple items in parallel.

        Args:
            query: Inventory query
            quantity_needed: Quantity needed per item

        Returns:
            Parallel inventory check results
        """
        _log_msg = f"Executing parallel inventory check for {len(query.item_ids)} items"
        logger.info(_log_msg)

        start_time = datetime.now()

        # Create batches for parallel execution
        batches = [
            query.item_ids[i : i + self.batch_size]
            for i in range(0, len(query.item_ids), self.batch_size)
        ]

        # Execute batches in parallel
        batch_tasks = []
        for batch in batches:
            batch_query = InventoryQuery(
                item_ids=batch,
                warehouse_ids=query.warehouse_ids,
                check_types=query.check_types,
                priority=query.priority,
            )

            task = self._execute_batch_inventory_check(batch_query, quantity_needed)
            batch_tasks.append(task)

        # Execute batches with limited concurrency
        semaphore = asyncio.Semaphore(self.max_concurrent_checks)

        async def execute_with_semaphore(task):
            async with semaphore:
                return await task

        batch_results = await asyncio.gather(
            *(execute_with_semaphore(task) for task in batch_tasks),
            return_exceptions=True,
        )

        # Aggregate results
        aggregated_results = {
            "query_type": "parallel_inventory_check",
            "total_items": len(query.item_ids),
            "batches_executed": len(batches),
            "execution_time": (datetime.now() - start_time).total_seconds(),
            "items": {},
            "summary": {
                "fully_available": 0,
                "partially_available": 0,
                "unavailable": 0,
                "needs_reorder": 0,
            },
        }

        for i, batch_result in enumerate(batch_results):
            if isinstance(batch_result, Exception):
                logger.error(f"Batch {i} failed: {batch_result}")
                continue

            if batch_result.get("success"):
                batch_items = batch_result.get("items", {})
                aggregated_results["items"].update(batch_items)

                # Update summary
                for item_result in batch_items.values():
                    if item_result.get("fully_available"):
                        aggregated_results["summary"]["fully_available"] += 1
                    elif item_result.get("partially_available"):
                        aggregated_results["summary"]["partially_available"] += 1
                    else:
                        aggregated_results["summary"]["unavailable"] += 1

                    if item_result.get("below_reorder_point"):
                        aggregated_results["summary"]["needs_reorder"] += 1

        return {
            "success": True,
            "data": aggregated_results,
            "metadata": {
                "check_type": query.check_types[0].value,
                "parallel_execution": True,
                "max_concurrency": self.max_concurrent_checks,
            },
        }

    async def _execute_batch_inventory_check(
        self, query: InventoryQuery, quantity_needed: int
    ) -> Dict[str, Any]:
        """
        Execute inventory check for a batch of items.

        Args:
            query: Inventory query for the batch
            quantity_needed: Quantity needed per item

        Returns:
            Batch inventory check results
        """
        batch_results = {}

        # Check each item in the batch
        for item_id in query.item_ids:
            try:
                # Check cache first
                cached_result = self._get_from_cache(item_id, query.warehouse_ids)
                if cached_result:
                    batch_results[item_id] = cached_result
                    continue

                # Execute actual inventory check
                item_result = await self._check_single_item(
                    item_id, query.warehouse_ids, query.check_types, quantity_needed
                )

                batch_results[item_id] = item_result

                # Cache the result
                self._add_to_cache(item_id, item_result, query.warehouse_ids)

            except Exception as e:
                logger.error(f"Failed to check inventory for item {item_id}: {e}")
                batch_results[item_id] = {
                    "item_id": item_id,
                    "error": str(e),
                    "available": False,
                    "status": "error",
                }

        return {
            "success": True,
            "batch_size": len(query.item_ids),
            "items": batch_results,
        }

    async def _execute_single_inventory_check(
        self, item_id: str, query: InventoryQuery, quantity_needed: int
    ) -> Dict[str, Any]:
        """
        Execute inventory check for a single item.

        Args:
            item_id: Item ID
            query: Inventory query
            quantity_needed: Quantity needed

        Returns:
            Single item inventory check result
        """
        logger.debug(f"Checking inventory for single item: {item_id}")

        # Check cache first
        cached_result = self._get_from_cache(item_id, query.warehouse_ids)
        if cached_result:
            cached_result["from_cache"] = True
            return {
                "success": True,
                "data": cached_result,
                "metadata": {"cached": True},
            }

        # Execute actual check
        try:
            item_result = await self._check_single_item(
                item_id, query.warehouse_ids, query.check_types, quantity_needed
            )

            # Cache the result
            self._add_to_cache(item_id, item_result, query.warehouse_ids)

            return {"success": True, "data": item_result, "metadata": {"cached": False}}

        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to check inventory for {item_id}: {str(e)}",
            }

    async def _check_single_item(
        self,
        item_id: str,
        warehouse_ids: Optional[List[str]],
        check_types: List[InventoryCheckType],
        quantity_needed: int,
    ) -> Dict[str, Any]:
        """
        Check inventory for a single item.

        Args:
            item_id: Item ID
            warehouse_ids: Warehouse IDs to check
            check_types: Types of checks to perform
            quantity_needed: Quantity needed

        Returns:
            Single item inventory details
        """
        # Determine which warehouses to check
        warehouses_to_check = warehouse_ids or list(self.warehouses.keys())

        # Get stock levels from all specified warehouses
        stock_levels = []
        for warehouse_id in warehouses_to_check:
            if warehouse_id in self.warehouses:
                stock = await self._get_stock_level(item_id, warehouse_id)
                if stock:
                    stock_levels.append(stock)

        # Calculate total available quantity
        total_quantity = sum(stock.quantity_available for stock in stock_levels)
        total_reserved = sum(stock.quantity_reserved for stock in stock_levels)
        total_on_order = sum(stock.quantity_on_order for stock in stock_levels)

        # Check availability
        fully_available = total_quantity >= quantity_needed
        partially_available = total_quantity > 0

        # Check reorder point
        reorder_point = self.reorder_points.get(item_id, 0)
        safety_stock = self.safety_stock_levels.get(item_id, 0)
        below_reorder_point = total_quantity <= reorder_point
        below_safety_stock = total_quantity <= safety_stock

        # Perform additional checks based on check_types
        additional_checks = {}
        for check_type in check_types:
            if check_type == InventoryCheckType.QUALITY:
                additional_checks["quality_status"] = await self._check_quality(
                    item_id, stock_levels
                )
            elif check_type == InventoryCheckType.EXPIRY:
                additional_checks["expiry_status"] = await self._check_expiry(
                    item_id, stock_levels
                )
            elif check_type == InventoryCheckType.LOCATION:
                additional_checks["optimal_location"] = (
                    await self._find_optimal_location(
                        item_id, quantity_needed, stock_levels
                    )
                )

        # Build result
        result = {
            "item_id": item_id,
            "total_quantity_available": total_quantity,
            "total_quantity_reserved": total_reserved,
            "total_quantity_on_order": total_on_order,
            "quantity_needed": quantity_needed,
            "fully_available": fully_available,
            "partially_available": partially_available,
            "availability_percentage": (
                min(100, (total_quantity / quantity_needed * 100))
                if quantity_needed > 0
                else 100
            ),
            "below_reorder_point": below_reorder_point,
            "below_safety_stock": below_safety_stock,
            "reorder_point": reorder_point,
            "safety_stock_level": safety_stock,
            "stock_levels": [stock.dict() for stock in stock_levels],
            "warehouses_checked": warehouses_to_check,
            "additional_checks": additional_checks,
            "recommendations": await self._generate_item_recommendations(
                item_id, total_quantity, quantity_needed, below_reorder_point
            ),
        }

        return result

    async def _get_stock_level(
        self, item_id: str, warehouse_id: str
    ) -> Optional[StockLevel]:
        """
        Get stock level for an item in a warehouse.

        This method retrieves current stock information from the inventory source
        (ERP/WMS system in production). It handles various data sources and provides
        fallback mock data for development/testing.

        Args:
            item_id: Item ID to query
            warehouse_id: Warehouse ID where stock is located

        Returns:
            StockLevel object with current inventory information, or None if not found
        """
        try:
            # First, try to get data from the configured inventory source
            if self.inventory_source and hasattr(
                self.inventory_source, "get_stock_level"
            ):
                try:
                    stock_data = await self._get_stock_from_source(
                        item_id, warehouse_id
                    )
                    if stock_data:
                        return stock_data
                except Exception as e:
                    _warn = (
                        f"Failed to get stock from inventory source for {item_id} "
                        f"at {warehouse_id}: {e}"
                    )
                    logger.warning(_warn)

            # Verify warehouse exists
            warehouse = self.warehouses.get(warehouse_id)
            if not warehouse:
                logger.warning(f"Warehouse {warehouse_id} not found")
                return None

            # Generate realistic mock data for development/testing
            stock_level = await self._generate_mock_stock_level(
                item_id, warehouse_id, warehouse
            )

            return stock_level

        except Exception as e:
            logger.error(
                f"Error getting stock level for {item_id} at {warehouse_id}: {e}"
            )
            return None

    async def _get_stock_from_source(
        self, item_id: str, warehouse_id: str
    ) -> Optional[StockLevel]:
        """
        Retrieve stock level from the configured inventory source.

        Args:
            item_id: Item ID
            warehouse_id: Warehouse ID

        Returns:
            StockLevel object or None
        """
        try:
            # Check if method is async
            if asyncio.iscoroutinefunction(self.inventory_source.get_stock_level):
                stock_data = await self.inventory_source.get_stock_level(
                    item_id, warehouse_id
                )
            else:
                stock_data = self.inventory_source.get_stock_level(
                    item_id, warehouse_id
                )

            # Convert to StockLevel if necessary
            if stock_data and not isinstance(stock_data, StockLevel):
                stock_data = StockLevel(**stock_data)

            return stock_data

        except Exception as e:
            logger.error(f"Error retrieving stock from source: {e}")
            raise

    async def _generate_mock_stock_level(
        self, item_id: str, warehouse_id: str, warehouse: Warehouse
    ) -> StockLevel:
        """
        Generate realistic mock stock data for development/testing.

        The mock data considers:
        - Item reorder points and safety stock
        - Warehouse specializations and capacity
        - Realistic quantity distributions
        - Quality status probabilities

        Args:
            item_id: Item ID
            warehouse_id: Warehouse ID
            warehouse: Warehouse object

        Returns:
            StockLevel object with mock data
        """
        import random

        # Get item parameters
        reorder_point = self.reorder_points.get(item_id, 50)
        safety_stock = self.safety_stock_levels.get(item_id, int(reorder_point * 0.5))

        # Determine if item is typically stocked in this warehouse
        # Items are more likely to be in specialized warehouses. Use safe access
        # in case `Warehouse` model does not define `specializations`.
        specializations = getattr(warehouse, "specializations", []) or []
        try:
            specialization_keys = [s.replace("_", " ") for s in specializations]
        except Exception:
            specialization_keys = []

        is_specialized = any(spec in item_id.lower() for spec in specialization_keys)

        stock_probability = 0.8 if is_specialized else 0.5

        if random.random() > stock_probability:
            # Item not stocked at this location
            return StockLevel(
                item_id=item_id,
                warehouse_id=warehouse_id,
                warehouse_name=warehouse.name,
                quantity_available=0,
                quantity_reserved=0,
                quantity_on_order=0,
                last_updated=datetime.now().isoformat(),
                location_codes=[],
                batch_numbers=[],
                quality_status="approved",
            )

        # Generate stock quantities based on reorder point
        # Stock typically ranges from safety stock to 2-3x reorder point
        min_stock = int(safety_stock * 0.5)
        max_stock = int(reorder_point * 2.5)
        base_quantity = random.randint(min_stock, max_stock)

        # Reserve some stock (typically 10-30% for active items)
        reservation_rate = random.uniform(0.1, 0.3)
        reserved = int(base_quantity * reservation_rate)
        available = base_quantity - reserved

        # If stock is low, simulate incoming orders
        on_order = 0
        if base_quantity < reorder_point:
            order_quantity = random.randint(reorder_point, reorder_point * 2)
            on_order = order_quantity

        # Generate location codes based on warehouse size
        num_locations = random.randint(1, 3) if available > 50 else 1
        location_codes = [
            f"{warehouse_id}-AISLE-{random.randint(1, 20)}-BIN-{random.randint(1, 100)}"
            for _ in range(num_locations)
        ]

        # Generate batch numbers (1-2 batches typically)
        num_batches = random.randint(1, 2)
        batch_numbers = [
            f"BATCH-{datetime.now().year}{random.randint(1000, 9999)}"
            for _ in range(num_batches)
        ]

        # Quality status (95% approved, 4% hold, 1% rejected)
        quality_roll = random.random()
        if quality_roll < 0.95:
            quality_status = "approved"
        elif quality_roll < 0.99:
            quality_status = "hold"
        else:
            quality_status = "rejected"

        # If not approved, reduce available quantity
        if quality_status != "approved":
            quality_impact = int(available * random.uniform(0.2, 0.5))
            available -= quality_impact
            reserved += quality_impact

        return StockLevel(
            item_id=item_id,
            warehouse_id=warehouse_id,
            warehouse_name=warehouse.name,
            quantity_available=max(0, available),
            quantity_reserved=reserved,
            quantity_on_order=on_order,
            last_updated=datetime.now().isoformat(),
            location_codes=location_codes,
            batch_numbers=batch_numbers,
            quality_status=quality_status,
        )

    async def _check_quality(
        self, item_id: str, stock_levels: List[StockLevel]
    ) -> Dict[str, Any]:
        """Check quality status for an item across warehouses."""
        approved = 0
        on_hold = 0
        rejected = 0

        for stock in stock_levels:
            if stock.quality_status == "approved":
                approved += stock.quantity_available
            elif stock.quality_status == "hold":
                on_hold += stock.quantity_available
            else:
                rejected += stock.quantity_available

        total = approved + on_hold + rejected

        return {
            "approved_quantity": approved,
            "on_hold_quantity": on_hold,
            "rejected_quantity": rejected,
            "approval_rate": (approved / total * 100) if total > 0 else 0,
            "requires_attention": on_hold > 0 or rejected > 0,
        }

    async def _check_expiry(
        self, item_id: str, stock_levels: List[StockLevel]
    ) -> Dict[str, Any]:
        """Check expiry status for an item."""
        import random

        expiring_soon = 0
        expired = 0
        good = 0

        for stock in stock_levels:
            # Mock expiry dates
            days_to_expiry = random.randint(-30, 365)

            if days_to_expiry < 0:
                expired += stock.quantity_available
            elif days_to_expiry <= 30:
                expiring_soon += stock.quantity_available
            else:
                good += stock.quantity_available

        total = expiring_soon + expired + good

        return {
            "expiring_soon_quantity": expiring_soon,
            "expired_quantity": expired,
            "good_quantity": good,
            "expiry_risk": (expiring_soon + expired) / total * 100 if total > 0 else 0,
            "requires_action": expiring_soon > 0 or expired > 0,
        }

    async def _find_optimal_location(
        self, item_id: str, quantity_needed: int, stock_levels: List[StockLevel]
    ) -> Dict[str, Any]:
        """Find optimal warehouse location for picking."""
        if not stock_levels:
            return {"optimal_warehouse": None, "reason": "No stock available"}

        # Simple algorithm: prefer warehouse with enough stock and shortest lead time
        suitable_warehouses = []

        for stock in stock_levels:
            if stock.quantity_available >= quantity_needed:
                warehouse = self.warehouses.get(stock.warehouse_id)
                if warehouse:
                    suitable_warehouses.append(
                        {
                            "warehouse_id": stock.warehouse_id,
                            "warehouse_name": warehouse.name,
                            "available_quantity": stock.quantity_available,
                            "lead_time_days": getattr(warehouse, "lead_time_days", 3),
                            "locations": stock.location_codes,
                        }
                    )

        if suitable_warehouses:
            # Sort by lead time (ascending) then by quantity (descending)
            suitable_warehouses.sort(
                key=lambda x: (x["lead_time_days"], -x["available_quantity"])
            )
            optimal = suitable_warehouses[0]

            return {
                "optimal_warehouse": optimal["warehouse_id"],
                "warehouse_name": optimal["warehouse_name"],
                "available_quantity": optimal["available_quantity"],
                "lead_time_days": optimal["lead_time_days"],
                "pick_locations": optimal["locations"],
                "selection_reason": (
                    f"Shortest lead time ({optimal['lead_time_days']} days) "
                    "with sufficient stock"
                ),
            }
        else:
            # No single warehouse has enough, suggest multiple
            total_available = sum(stock.quantity_available for stock in stock_levels)
            if total_available >= quantity_needed:
                # Suggest combination
                suggestions = []
                remaining = quantity_needed

                for stock in sorted(
                    stock_levels, key=lambda x: x.quantity_available, reverse=True
                ):
                    if remaining <= 0:
                        break

                    warehouse = self.warehouses.get(stock.warehouse_id)
                    if warehouse:
                        take = min(stock.quantity_available, remaining)
                        suggestions.append(
                            {
                                "warehouse_id": stock.warehouse_id,
                                "quantity": take,
                                "lead_time": warehouse.lead_time_days,
                            }
                        )
                        remaining -= take

                _selection_reason = "Combined stock from multiple warehouses needed"
                return {
                    "optimal_warehouse": "multiple",
                    "suggested_allocation": suggestions,
                    "total_lead_time": max(s["lead_time"] for s in suggestions),
                    "selection_reason": _selection_reason,
                }
            else:
                return {
                    "optimal_warehouse": None,
                    "reason": "Insufficient stock across all warehouses",
                }

    async def _generate_item_recommendations(
        self,
        item_id: str,
        current_quantity: int,
        quantity_needed: int,
        below_reorder_point: bool,
    ) -> List[Dict[str, Any]]:
        """Generate recommendations for an inventory item."""
        recommendations = []

        # Check if reorder is needed
        reorder_point = self.reorder_points.get(item_id, 0)
        safety_stock = self.safety_stock_levels.get(item_id, 0)

        if below_reorder_point:
            reorder_quantity = max(
                safety_stock * 2,  # Reorder up to 2x safety stock
                quantity_needed * 1.5,  # Or 1.5x current need
            )

            _msg_reorder = (
                f"Item below reorder point ({current_quantity} < " f"{reorder_point})"
            )
            _suggest = f"Reorder {reorder_quantity} units"
            recommendations.append(
                {
                    "type": "reorder",
                    "priority": (
                        "high" if current_quantity <= safety_stock else "medium"
                    ),
                    "message": _msg_reorder,
                    "suggested_action": _suggest,
                    "reason": "Maintain operational continuity",
                }
            )

        # Check if stock is excessive
        excess_threshold = reorder_point * 3
        if current_quantity > excess_threshold:
            excess = current_quantity - reorder_point * 2
            _msg_excess = (
                f"Excess inventory detected ({current_quantity} > "
                f"{excess_threshold})"
            )
            _suggest_excess = f"Consider redistributing {excess} units"
            recommendations.append(
                {
                    "type": "excess_stock",
                    "priority": "low",
                    "message": _msg_excess,
                    "suggested_action": _suggest_excess,
                    "reason": "Optimize working capital",
                }
            )

        # Check if stock is insufficient for immediate need
        if quantity_needed > 0 and current_quantity < quantity_needed:
            shortfall = quantity_needed - current_quantity
            _msg_short = (
                f"Insufficient stock for immediate need (shortfall: "
                f"{shortfall} units)"
            )
            recommendations.append(
                {
                    "type": "shortage",
                    "priority": "high",
                    "message": _msg_short,
                    "suggested_action": (
                        "Expedite existing orders or source " "alternative"
                    ),
                    "reason": "Meet current demand",
                }
            )

        return recommendations

    def _get_from_cache(
        self, item_id: str, warehouse_ids: Optional[List[str]]
    ) -> Optional[Dict[str, Any]]:
        """Get inventory result from cache."""
        cache_key = self._create_cache_key(item_id, warehouse_ids)
        cached = self.inventory_cache.get(cache_key)

        if cached:
            # Check if cache is still valid
            cached_time = cached.get("cached_at")
            if cached_time:
                cache_age = (
                    datetime.now() - datetime.fromisoformat(cached_time)
                ).total_seconds()
                if cache_age < self.cache_ttl:
                    return cached.get("data")

        return None

    def _add_to_cache(
        self, item_id: str, data: Dict[str, Any], warehouse_ids: Optional[List[str]]
    ):
        """Add inventory result to cache."""
        cache_key = self._create_cache_key(item_id, warehouse_ids)
        self.inventory_cache[cache_key] = {
            "data": data,
            "cached_at": datetime.now().isoformat(),
        }

        # Limit cache size
        if len(self.inventory_cache) > 1000:
            # Remove oldest entries
            oldest_keys = sorted(
                self.inventory_cache.keys(),
                key=lambda k: self.inventory_cache[k].get("cached_at", ""),
            )[:100]
            for key in oldest_keys:
                del self.inventory_cache[key]

    def _create_cache_key(
        self, item_id: str, warehouse_ids: Optional[List[str]]
    ) -> str:
        """Create cache key for inventory check."""
        warehouses = "-".join(sorted(warehouse_ids or []))
        return f"{item_id}:{warehouses}"

    async def _update_inventory(self, **kwargs) -> Dict[str, Any]:
        """Update inventory levels."""
        updates = kwargs.get("updates", [])

        if not updates:
            return {"success": False, "error": "No updates provided"}

        results = []
        for update in updates:
            try:
                result = await self._process_inventory_update(update)
                results.append(result)

                # Invalidate cache for this item
                self._invalidate_cache(
                    update.get("item_id"), update.get("warehouse_id")
                )

            except Exception as e:
                results.append(
                    {
                        "success": False,
                        "item_id": update.get("item_id"),
                        "error": str(e),
                    }
                )

        success_count = sum(1 for r in results if r.get("success"))

        return {
            "success": success_count == len(results),
            "data": {
                "total_updates": len(results),
                "successful_updates": success_count,
                "failed_updates": len(results) - success_count,
                "details": results,
            },
        }

    async def _process_inventory_update(self, update: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a single inventory update transaction.

        Handles various types of inventory transactions including:
        - Adjustments (manual corrections)
        - Receipts (goods received)
        - Issues (goods issued/consumed)
        - Transfers (between warehouses)
        - Returns (returned goods)

        Args:
            update: Dictionary containing update details with keys:
                - item_id: Item identifier
                - warehouse_id: Warehouse identifier
                                - transaction_type: Type of transaction (adjustment,
                                    receipt, issue, transfer, return)
                - quantity: Quantity change (positive or negative)
                - reason: Reason for the update
                - reference: Reference document (PO, WO, etc.)
                - destination_warehouse_id: For transfers

        Returns:
            Dictionary with update results including success status and new balances
        """
        try:
            # Validate required fields
            item_id = update.get("item_id")
            warehouse_id = update.get("warehouse_id")
            transaction_type = update.get("transaction_type", "adjustment")
            quantity = update.get("quantity", 0)

            if not item_id or not warehouse_id:
                return {
                    "success": False,
                    "error": "item_id and warehouse_id are required",
                }

            # Verify warehouse exists
            if warehouse_id not in self.warehouses:
                return {
                    "success": False,
                    "error": f"Warehouse {warehouse_id} not found",
                }

            # Get current stock level
            current_stock = await self._get_stock_level(item_id, warehouse_id)

            # Initialize stock if item doesn't exist in warehouse
            if not current_stock:
                current_stock = StockLevel(
                    item_id=item_id,
                    warehouse_id=warehouse_id,
                    warehouse_name=self.warehouses[warehouse_id].name,
                    quantity_available=0,
                    quantity_reserved=0,
                    quantity_on_order=0,
                    last_updated=datetime.now().isoformat(),
                    location_codes=[],
                    batch_numbers=[],
                    quality_status="approved",
                )

            # Store previous balance
            previous_balance = current_stock.quantity_available

            # Process transaction based on type
            result = {}

            if transaction_type == "adjustment":
                result = await self._process_adjustment(current_stock, quantity, update)

            elif transaction_type == "receipt":
                result = await self._process_receipt(current_stock, quantity, update)

            elif transaction_type == "issue":
                result = await self._process_issue(current_stock, quantity, update)

            elif transaction_type == "transfer":
                result = await self._process_transfer(current_stock, quantity, update)

            elif transaction_type == "return":
                result = await self._process_return(current_stock, quantity, update)

            elif transaction_type == "reserve":
                result = await self._process_reservation(
                    current_stock, quantity, update
                )

            elif transaction_type == "unreserve":
                result = await self._process_unreservation(
                    current_stock, quantity, update
                )

            else:
                return {
                    "success": False,
                    "error": f"Unknown transaction type: {transaction_type}",
                }

            # Check if update was successful
            if not result.get("success"):
                return result

            # Update timestamp
            current_stock.last_updated = datetime.now().isoformat()

            # In production, persist to database
            if self.inventory_source and hasattr(
                self.inventory_source, "update_stock_level"
            ):
                try:
                    if asyncio.iscoroutinefunction(
                        self.inventory_source.update_stock_level
                    ):
                        await self.inventory_source.update_stock_level(current_stock)
                    else:
                        self.inventory_source.update_stock_level(current_stock)
                except Exception as e:
                    logger.error(f"Failed to persist stock update: {e}")

            # Check inventory thresholds after update
            warnings = []
            reorder_point = self.reorder_points.get(item_id, 0)
            safety_stock = self.safety_stock_levels.get(item_id, 0)

            if current_stock.quantity_available <= safety_stock:
                _warn_msg = f"Stock at or below safety stock level ({safety_stock})"
                warnings.append({"type": "critical_low_stock", "message": _warn_msg})
            elif current_stock.quantity_available <= reorder_point:
                warnings.append(
                    {
                        "type": "reorder_needed",
                        "message": f"Stock at or below reorder point ({reorder_point})",
                    }
                )

            # Build response
            return {
                "success": True,
                "item_id": item_id,
                "warehouse_id": warehouse_id,
                "warehouse_name": self.warehouses[warehouse_id].name,
                "transaction_type": transaction_type,
                "quantity_change": result.get("quantity_change", quantity),
                "previous_balance": previous_balance,
                "new_balance": current_stock.quantity_available,
                "reserved": current_stock.quantity_reserved,
                "on_order": current_stock.quantity_on_order,
                "timestamp": current_stock.last_updated,
                "reference": update.get("reference"),
                "reason": update.get("reason"),
                "warnings": warnings,
                "additional_details": result.get("details", {}),
            }

        except Exception as e:
            logger.error(f"Error processing inventory update: {e}", exc_info=True)
            return {
                "success": False,
                "item_id": update.get("item_id"),
                "warehouse_id": update.get("warehouse_id"),
                "error": f"Failed to process update: {str(e)}",
            }

    async def _process_adjustment(
        self, stock: StockLevel, quantity: int, update: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process inventory adjustment (manual correction)."""
        # Adjustments can be positive or negative
        new_quantity = stock.quantity_available + quantity

        if new_quantity < 0:
            _err = f"Adjustment would result in negative inventory ({new_quantity})"
            return {"success": False, "error": _err}

        stock.quantity_available = new_quantity

        return {
            "success": True,
            "quantity_change": quantity,
            "details": {
                "adjustment_type": "manual" if quantity != 0 else "zero_adjustment",
                "reason": update.get("reason", "Manual inventory adjustment"),
            },
        }

    async def _process_receipt(
        self, stock: StockLevel, quantity: int, update: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process goods receipt."""
        if quantity <= 0:
            return {"success": False, "error": "Receipt quantity must be positive"}

        # Add to available stock
        stock.quantity_available += quantity

        # Reduce on-order if applicable
        if stock.quantity_on_order > 0:
            reduction = min(quantity, stock.quantity_on_order)
            stock.quantity_on_order -= reduction

        # Add batch number if provided
        batch_number = update.get("batch_number")
        if batch_number and batch_number not in stock.batch_numbers:
            stock.batch_numbers.append(batch_number)

        # Update location if provided
        location = update.get("location_code")
        if location and location not in stock.location_codes:
            stock.location_codes.append(location)

        return {
            "success": True,
            "quantity_change": quantity,
            "details": {
                "receipt_type": (
                    "purchase_order" if update.get("purchase_order") else "other"
                ),
                "purchase_order": update.get("purchase_order"),
                "batch_number": batch_number,
                "quality_status": update.get("quality_status", "approved"),
            },
        }

    async def _process_issue(
        self, stock: StockLevel, quantity: int, update: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process inventory issue/consumption."""
        if quantity <= 0:
            return {"success": False, "error": "Issue quantity must be positive"}

        # Check if sufficient stock available
        if stock.quantity_available < quantity:
            _err = (
                f"Insufficient stock for issue (available: {stock.quantity_available}, "
                f"requested: {quantity})"
            )
            return {"success": False, "error": _err}

        # Reduce available stock
        stock.quantity_available -= quantity

        return {
            "success": True,
            "quantity_change": -quantity,
            "details": {
                "issue_type": update.get("issue_type", "work_order"),
                "work_order": update.get("work_order"),
                "cost_center": update.get("cost_center"),
            },
        }

    async def _process_transfer(
        self, stock: StockLevel, quantity: int, update: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Process warehouse transfer with full implementation.

        Handles both source and destination warehouse updates for inter-warehouse
        transfers. Ensures data consistency and tracks transfer status.

        Args:
            stock: Source warehouse stock level
            quantity: Quantity to transfer
            update: Update details including destination_warehouse_id

        Returns:
            Dictionary with transfer results
        """
        destination_warehouse_id = update.get("destination_warehouse_id")

        # Validate destination warehouse
        if not destination_warehouse_id:
            return {
                "success": False,
                "error": "destination_warehouse_id required for transfers",
            }

        if destination_warehouse_id not in self.warehouses:
            return {
                "success": False,
                "error": f"Destination warehouse {destination_warehouse_id} not found",
            }

        # Validate source and destination are different
        if stock.warehouse_id == destination_warehouse_id:
            return {
                "success": False,
                "error": "Source and destination warehouses must be different",
            }

        # Validate quantity
        if quantity <= 0:
            return {"success": False, "error": "Transfer quantity must be positive"}

        if stock.quantity_available < quantity:
            _err = (
                f"Insufficient stock for transfer (available: "
                f"{stock.quantity_available}, requested: {quantity})"
            )
            return {"success": False, "error": _err}

        # Generate transfer ID if not provided
        transfer_id = (
            update.get("transfer_id")
            or f"TXF-{datetime.now().strftime('%Y%m%d%H%M%S')}-{stock.item_id[:8]}"
        )

        try:
            # Step 1: Reduce from source warehouse
            stock.quantity_available -= quantity
            _tmsg = (
                f"Transfer {transfer_id}: Reduced {quantity} units from "
                f"{stock.warehouse_id}"
            )
            logger.info(_tmsg)

            # Step 2: Get or create destination stock level
            dest_stock = await self._get_stock_level(
                stock.item_id, destination_warehouse_id
            )

            if not dest_stock:
                # Create new stock entry at destination
                dest_stock = StockLevel(
                    item_id=stock.item_id,
                    warehouse_id=destination_warehouse_id,
                    warehouse_name=self.warehouses[destination_warehouse_id].name,
                    quantity_available=0,
                    quantity_reserved=0,
                    quantity_on_order=0,
                    last_updated=datetime.now().isoformat(),
                    location_codes=[],
                    batch_numbers=[],
                    quality_status="approved",
                )
                _tmsg2 = (
                    f"Transfer {transfer_id}: Created new stock record at "
                    f"{destination_warehouse_id}"
                )
                logger.info(_tmsg2)

            # Step 3: Add to destination warehouse
            dest_stock.quantity_available += quantity
            dest_stock.last_updated = datetime.now().isoformat()

            # Transfer batch numbers if available
            if stock.batch_numbers:
                for batch in stock.batch_numbers:
                    if batch not in dest_stock.batch_numbers:
                        dest_stock.batch_numbers.append(batch)

            # Set default location if provided
            destination_location = update.get("destination_location")
            if (
                destination_location
                and destination_location not in dest_stock.location_codes
            ):
                dest_stock.location_codes.append(destination_location)

            _tmsg3 = (
                f"Transfer {transfer_id}: Added {quantity} units to "
                f"{destination_warehouse_id}"
            )
            logger.info(_tmsg3)

            # Step 4: Persist changes if inventory source is available
            if self.inventory_source and hasattr(
                self.inventory_source, "update_stock_level"
            ):
                try:
                    # Update source warehouse
                    if asyncio.iscoroutinefunction(
                        self.inventory_source.update_stock_level
                    ):
                        await self.inventory_source.update_stock_level(stock)
                        # Update destination warehouse
                        await self.inventory_source.update_stock_level(dest_stock)
                    else:
                        self.inventory_source.update_stock_level(stock)
                        self.inventory_source.update_stock_level(dest_stock)

                    _tmsg4 = (
                        f"Transfer {transfer_id}: Persisted changes to "
                        f"inventory source"
                    )
                    logger.info(_tmsg4)
                except Exception as e:
                    _tmsg5 = (
                        f"Transfer {transfer_id}: Failed to persist changes: " f"{e}"
                    )
                    logger.error(_tmsg5)
                    # Note: In production, this should trigger a rollback or
                    # compensation transaction

            # Step 5: Invalidate cache for both warehouses
            self._invalidate_cache(stock.item_id, stock.warehouse_id)
            self._invalidate_cache(stock.item_id, destination_warehouse_id)

            # Step 6: Record transfer in transfer log if available
            if self.inventory_source and hasattr(self.inventory_source, "log_transfer"):
                try:
                    transfer_record = {
                        "transfer_id": transfer_id,
                        "item_id": stock.item_id,
                        "source_warehouse_id": stock.warehouse_id,
                        "destination_warehouse_id": destination_warehouse_id,
                        "quantity": quantity,
                        "transfer_date": datetime.now().isoformat(),
                        "reason": update.get("reason", "Inter-warehouse transfer"),
                        "reference": update.get("reference"),
                        "status": "completed",
                    }

                    if asyncio.iscoroutinefunction(self.inventory_source.log_transfer):
                        await self.inventory_source.log_transfer(transfer_record)
                    else:
                        self.inventory_source.log_transfer(transfer_record)
                except Exception as e:
                    logger.warning(
                        f"Transfer {transfer_id}: Failed to log transfer: {e}"
                    )

            # Return success with detailed information
            return {
                "success": True,
                "quantity_change": -quantity,
                "details": {
                    "transfer_type": "inter_warehouse",
                    "transfer_id": transfer_id,
                    "source_warehouse": stock.warehouse_id,
                    "source_warehouse_name": stock.warehouse_name,
                    "destination_warehouse": destination_warehouse_id,
                    "destination_warehouse_name": self.warehouses[
                        destination_warehouse_id
                    ].name,
                    "quantity_transferred": quantity,
                    "source_new_balance": stock.quantity_available,
                    "destination_new_balance": dest_stock.quantity_available,
                    "transfer_date": datetime.now().isoformat(),
                    "reason": update.get("reason", "Inter-warehouse transfer"),
                    "reference": update.get("reference"),
                    "destination_location": destination_location,
                    "batch_numbers_transferred": (
                        stock.batch_numbers if stock.batch_numbers else []
                    ),
                },
            }

        except Exception as e:
            logger.error(
                f"Transfer {transfer_id}: Failed to complete transfer: {e}",
                exc_info=True,
            )
            return {
                "success": False,
                "error": f"Transfer failed: {str(e)}",
                "details": {
                    "transfer_id": transfer_id,
                    "source_warehouse": stock.warehouse_id,
                    "destination_warehouse": destination_warehouse_id,
                    "quantity": quantity,
                },
            }

    async def _process_return(
        self, stock: StockLevel, quantity: int, update: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process inventory return."""
        if quantity <= 0:
            return {"success": False, "error": "Return quantity must be positive"}

        # Add to available stock
        stock.quantity_available += quantity

        # Set quality status based on return type
        quality_status = update.get("quality_status", "hold")

        return {
            "success": True,
            "quantity_change": quantity,
            "details": {
                "return_type": update.get("return_type", "customer_return"),
                "return_reason": update.get("reason"),
                "quality_status": quality_status,
                "requires_inspection": quality_status == "hold",
            },
        }

    async def _process_reservation(
        self, stock: StockLevel, quantity: int, update: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process inventory reservation."""
        if quantity <= 0:
            return {"success": False, "error": "Reservation quantity must be positive"}

        if stock.quantity_available < quantity:
            _err = (
                f"Insufficient stock for reservation (available: "
                f"{stock.quantity_available})"
            )
            return {"success": False, "error": _err}

        # Move from available to reserved
        stock.quantity_available -= quantity
        stock.quantity_reserved += quantity

        return {
            "success": True,
            "quantity_change": 0,  # No net change in total stock
            "details": {
                "reservation_type": "order_allocation",
                "order_number": update.get("order_number"),
                "reserved_for": update.get("reserved_for"),
            },
        }

    async def _process_unreservation(
        self, stock: StockLevel, quantity: int, update: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process inventory unreservation (release reservation)."""
        if quantity <= 0:
            return {
                "success": False,
                "error": "Unreservation quantity must be positive",
            }

        if stock.quantity_reserved < quantity:
            _err = f"Insufficient reserved stock (reserved: {stock.quantity_reserved})"
            return {"success": False, "error": _err}

        # Move from reserved back to available
        stock.quantity_reserved -= quantity
        stock.quantity_available += quantity

        return {
            "success": True,
            "quantity_change": 0,  # No net change in total stock
            "details": {
                "unreservation_reason": update.get("reason", "Reservation released"),
                "order_number": update.get("order_number"),
            },
        }

    def _invalidate_cache(self, item_id: Optional[str], warehouse_id: Optional[str]):
        """Invalidate cache entries for an item."""
        if not item_id:
            return

        keys_to_remove = []
        for key in self.inventory_cache.keys():
            if item_id in key and (not warehouse_id or warehouse_id in key):
                keys_to_remove.append(key)

        for key in keys_to_remove:
            del self.inventory_cache[key]

    async def _optimize_inventory(self, **kwargs) -> Dict[str, Any]:
        """Optimize inventory levels and allocation."""
        # Analyze current inventory
        analysis = await self._analyze_inventory_performance()

        # Generate optimization recommendations
        recommendations = await self._generate_optimization_recommendations(analysis)

        # Calculate potential savings
        savings_estimate = await self._estimate_savings(recommendations)

        return {
            "success": True,
            "data": {
                "analysis": analysis,
                "recommendations": recommendations,
                "savings_estimate": savings_estimate,
                "optimization_areas": [
                    "stock_levels",
                    "warehouse_allocation",
                    "reorder_points",
                    "safety_stock",
                ],
            },
        }

    async def _analyze_inventory_performance(self) -> Dict[str, Any]:
        """
        Analyze comprehensive inventory performance metrics.

        Evaluates key inventory KPIs including turnover, service levels,
        carrying costs, stockout frequency, and identifies optimization opportunities.

        Returns:
            Dictionary containing detailed performance metrics and analysis
        """
        logger.info("Starting inventory performance analysis")
        start_time = datetime.now()

        try:
            # Initialize metrics
            total_items_analyzed = 0
            total_inventory_value = 0
            excess_inventory_value = 0
            slow_moving_items = []
            stockout_items = []
            high_turnover_items = []
            obsolescence_risk_items = []

            # Get all unique item IDs from reorder points
            all_item_ids = list(self.reorder_points.keys())
            total_items_analyzed = len(all_item_ids)

            # Analyze each item across all warehouses
            item_metrics = {}

            for item_id in all_item_ids:
                try:
                    # Get stock levels across all warehouses
                    stock_levels = []
                    for warehouse_id in self.warehouses.keys():
                        stock = await self._get_stock_level(item_id, warehouse_id)
                        if stock and stock.quantity_available > 0:
                            stock_levels.append(stock)

                    if not stock_levels:
                        continue

                    # Calculate item metrics
                    total_stock = sum(s.quantity_available for s in stock_levels)
                    _total_reserved = sum(s.quantity_reserved for s in stock_levels)
                    _total_on_order = sum(s.quantity_on_order for s in stock_levels)

                    reorder_point = self.reorder_points.get(item_id, 0)
                    safety_stock = self.safety_stock_levels.get(item_id, 0)

                    # Calculate estimated value (mock unit cost based on item type)
                    unit_cost = self._estimate_unit_cost(item_id)
                    item_value = total_stock * unit_cost
                    total_inventory_value += item_value

                    # Calculate turnover rate (annual demand / average inventory)
                    # Mock historical demand based on item characteristics
                    annual_demand = self._estimate_annual_demand(item_id, reorder_point)
                    avg_inventory = (total_stock + reorder_point) / 2
                    turnover = annual_demand / avg_inventory if avg_inventory > 0 else 0

                    # Identify excess inventory (stock > 3x reorder point)
                    excess_threshold = reorder_point * 3
                    if total_stock > excess_threshold:
                        excess_qty = total_stock - (reorder_point * 2)
                        excess_value = excess_qty * unit_cost
                        excess_inventory_value += excess_value

                        slow_moving_items.append(
                            {
                                "item_id": item_id,
                                "current_stock": total_stock,
                                "excess_quantity": excess_qty,
                                "excess_value": excess_value,
                                "reorder_point": reorder_point,
                            }
                        )

                    # Identify high turnover items (turnover > 12)
                    if turnover > 12:
                        high_turnover_items.append(
                            {
                                "item_id": item_id,
                                "turnover_rate": turnover,
                                "current_stock": total_stock,
                                "annual_demand": annual_demand,
                            }
                        )

                    # Identify stockout risk items (stock < safety stock)
                    if total_stock < safety_stock:
                        stockout_items.append(
                            {
                                "item_id": item_id,
                                "current_stock": total_stock,
                                "safety_stock": safety_stock,
                                "shortage": safety_stock - total_stock,
                            }
                        )

                    # Identify obsolescence risk (turnover < 1 and high stock)
                    if turnover < 1 and total_stock > reorder_point:
                        obsolescence_risk_items.append(
                            {
                                "item_id": item_id,
                                "turnover_rate": turnover,
                                "current_stock": total_stock,
                                "months_of_supply": (
                                    (total_stock / (annual_demand / 12))
                                    if annual_demand > 0
                                    else float("inf")
                                ),
                            }
                        )

                    # Store item metrics
                    item_metrics[item_id] = {
                        "total_stock": total_stock,
                        "turnover_rate": round(turnover, 2),
                        "item_value": round(item_value, 2),
                        "annual_demand": annual_demand,
                        "stockout_risk": total_stock < safety_stock,
                    }

                except Exception as e:
                    logger.warning(f"Failed to analyze item {item_id}: {e}")
                    continue

            # Calculate aggregate metrics
            if total_items_analyzed > 0:
                # Overall turnover rate (weighted average)
                total_demand_value = sum(
                    m["annual_demand"] * self._estimate_unit_cost(item_id)
                    for item_id, m in item_metrics.items()
                )
                avg_turnover_rate = (
                    total_demand_value / total_inventory_value
                    if total_inventory_value > 0
                    else 0
                )

                # Service level (percentage of items not at stockout risk)
                items_in_stock = sum(
                    1 for m in item_metrics.values() if not m["stockout_risk"]
                )
                service_level = (
                    (items_in_stock / total_items_analyzed * 100)
                    if total_items_analyzed > 0
                    else 0
                )

                # Carrying cost (percentage of inventory value)
                # Typical carrying costs: 20-25% of inventory value annually
                carrying_cost_percentage = 22.5  # Industry standard
                annual_carrying_cost = total_inventory_value * (
                    carrying_cost_percentage / 100
                )

                # Stockout frequency (quarterly estimate)
                stockout_frequency = len(stockout_items) / 4  # Estimated per quarter

                # Obsolescence risk percentage
                obsolescence_value = sum(
                    item_metrics.get(item["item_id"], {}).get("item_value", 0)
                    for item in obsolescence_risk_items
                )
                obsolescence_risk_pct = (
                    (obsolescence_value / total_inventory_value * 100)
                    if total_inventory_value > 0
                    else 0
                )
            else:
                avg_turnover_rate = 0
                service_level = 0
                annual_carrying_cost = 0
                stockout_frequency = 0
                obsolescence_risk_pct = 0

            # Calculate inventory health score (0-100)
            health_score = self._calculate_inventory_health_score(
                avg_turnover_rate,
                service_level,
                len(slow_moving_items),
                len(stockout_items),
                obsolescence_risk_pct,
            )

            execution_time = (datetime.now() - start_time).total_seconds()

            logger.info(
                f"Inventory performance analysis completed in {execution_time:.2f}s"
            )

            return {
                "analysis_timestamp": datetime.now().isoformat(),
                "execution_time_seconds": round(execution_time, 2),
                "total_items_analyzed": total_items_analyzed,
                "total_inventory_value": round(total_inventory_value, 2),
                # Key Performance Indicators
                "turnover_rate": round(avg_turnover_rate, 2),
                "service_level": round(service_level, 2),
                "carrying_cost_percentage": carrying_cost_percentage,
                "annual_carrying_cost": round(annual_carrying_cost, 2),
                "stockout_frequency": round(stockout_frequency, 2),
                "inventory_health_score": round(health_score, 2),
                # Problem Areas
                "excess_inventory_value": round(excess_inventory_value, 2),
                "excess_inventory_percentage": round(
                    (
                        (excess_inventory_value / total_inventory_value * 100)
                        if total_inventory_value > 0
                        else 0
                    ),
                    2,
                ),
                "slow_moving_items": len(slow_moving_items),
                "slow_moving_items_details": slow_moving_items[:10],  # Top 10
                "stockout_risk_items": len(stockout_items),
                "stockout_risk_items_details": stockout_items[:10],  # Top 10
                "obsolescence_risk": round(obsolescence_risk_pct, 2),
                "obsolescence_risk_items": len(obsolescence_risk_items),
                "obsolescence_risk_items_details": obsolescence_risk_items[
                    :10
                ],  # Top 10
                # Opportunities
                "high_turnover_items": len(high_turnover_items),
                "high_turnover_items_details": high_turnover_items[:10],  # Top 10
                # Benchmarks
                "benchmarks": {
                    "target_turnover_rate": 6.0,
                    "target_service_level": 95.0,
                    "target_carrying_cost": 20.0,
                    "target_health_score": 80.0,
                },
                # Recommendations Summary
                "requires_attention": {
                    "excess_inventory": excess_inventory_value > 50000,
                    "low_service_level": service_level < 90,
                    "high_obsolescence_risk": obsolescence_risk_pct > 10,
                    "poor_turnover": avg_turnover_rate < 4,
                },
            }

        except Exception as e:
            logger.error(f"Failed to analyze inventory performance: {e}", exc_info=True)
            return {
                "error": str(e),
                "analysis_timestamp": datetime.now().isoformat(),
                "total_items_analyzed": 0,
                "turnover_rate": 0,
                "service_level": 0,
                "carrying_cost_percentage": 0,
                "stockout_frequency": 0,
                "excess_inventory_value": 0,
                "slow_moving_items": 0,
                "obsolescence_risk": 0,
            }

    def _estimate_unit_cost(self, item_id: str) -> float:
        """
        Estimate unit cost for an item based on item type.

        In production, this would retrieve actual costs from ERP system.
        """
        # High-performance alloys (expensive)
        if any(
            x in item_id
            for x in ["IN-718", "TI-6AL-4V", "HA-230", "RENE-41", "WASPALOY"]
        ):
            return 500.0

        # Coatings and treatments (moderate-high)
        elif any(x in item_id for x in ["CERAMIC", "THERMAL", "CORROSION"]):
            return 250.0

        # Electronics and sensors (moderate-high)
        elif any(x in item_id for x in ["SENSOR", "CONTROL"]):
            return 300.0

        # Fasteners and hardware (low)
        elif any(x in item_id for x in ["BOLT", "NUT", "RIVET", "WASHER"]):
            return 5.0

        # Seals and gaskets (moderate)
        elif any(x in item_id for x in ["GASKET", "O-RING", "SEAL"]):
            return 25.0

        # Default
        else:
            return 100.0

    def _estimate_annual_demand(self, item_id: str, reorder_point: int) -> int:
        """
        Estimate annual demand based on reorder point and item characteristics.

        In production, this would use historical transaction data.
        """
        # Fasteners and hardware typically have high demand
        if any(x in item_id for x in ["BOLT", "NUT", "RIVET", "WASHER"]):
            return reorder_point * 24  # High turnover

        # Seals and gaskets (moderate-high demand)
        elif any(x in item_id for x in ["GASKET", "O-RING", "SEAL"]):
            return reorder_point * 18

        # Alloys and materials (moderate demand)
        elif any(x in item_id for x in ["IN-718", "TI-6AL-4V", "HA-230"]):
            return reorder_point * 12

        # Electronics and sensors (lower demand)
        elif any(x in item_id for x in ["SENSOR", "CONTROL"]):
            return reorder_point * 8

        # Coatings (lower demand)
        elif any(x in item_id for x in ["CERAMIC", "THERMAL", "CORROSION"]):
            return reorder_point * 10

        # Default: moderate turnover
        else:
            return reorder_point * 12

    def _calculate_inventory_health_score(
        self,
        turnover_rate: float,
        service_level: float,
        slow_moving_count: int,
        stockout_count: int,
        obsolescence_pct: float,
    ) -> float:
        """
        Calculate overall inventory health score (0-100).

        Higher scores indicate better inventory management.
        """
        # Turnover component (0-30 points)
        # Target: 6.0, Excellent: >8.0
        turnover_score = min(30, (turnover_rate / 8.0) * 30)

        # Service level component (0-30 points)
        # Target: 95%, Excellent: >98%
        service_score = min(30, (service_level / 98.0) * 30)

        # Slow moving penalty (0-15 points deduction)
        slow_moving_penalty = min(15, slow_moving_count * 0.5)

        # Stockout penalty (0-15 points deduction)
        stockout_penalty = min(15, stockout_count * 0.5)

        # Obsolescence penalty (0-10 points deduction)
        obsolescence_penalty = min(10, obsolescence_pct)

        # Calculate final score
        health_score = (
            turnover_score
            + service_score
            + 20  # Base score for operational inventory
            - slow_moving_penalty
            - stockout_penalty
            - obsolescence_penalty
        )

        return max(0, min(100, health_score))

    async def _generate_optimization_recommendations(
        self, analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate optimization recommendations."""
        recommendations = []

        # Example recommendations based on analysis
        if analysis.get("excess_inventory_value", 0) > 100000:
            _impact = (
                f"Reduce excess inventory by $"
                f"{analysis['excess_inventory_value'] * 0.3:,.0f}"
            )
            recommendations.append(
                {
                    "type": "excess_reduction",
                    "priority": "high",
                    "action": "Implement inventory reduction program",
                    "expected_impact": _impact,
                    "timeline": "3 months",
                }
            )

        if analysis.get("service_level", 0) < 95:
            _svc = (
                f"Increase service level to {min(98, analysis['service_level'] + 3)}%"
            )
            recommendations.append(
                {
                    "type": "service_level",
                    "priority": "medium",
                    "action": "Adjust safety stock levels for critical items",
                    "expected_impact": _svc,
                    "timeline": "1 month",
                }
            )

        if analysis.get("turnover_rate", 0) < 4:
            _turn = f"Increase turnover rate to {analysis['turnover_rate'] + 0.5}"
            recommendations.append(
                {
                    "type": "turnover",
                    "priority": "medium",
                    "action": "Review and adjust reorder points",
                    "expected_impact": _turn,
                    "timeline": "2 months",
                }
            )

        return recommendations

    async def _estimate_savings(
        self, recommendations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Estimate potential savings from optimization."""
        total_estimated_savings = 0
        savings_by_type = {}

        for rec in recommendations:
            savings = 0
            if rec["type"] == "excess_reduction":
                savings = 50000  # Example
            elif rec["type"] == "service_level":
                savings = 20000  # Reduced stockouts
            elif rec["type"] == "turnover":
                savings = 15000  # Reduced carrying costs

            total_estimated_savings += savings
            savings_by_type[rec["type"]] = savings

        return {
            "total_estimated_annual_savings": total_estimated_savings,
            "savings_by_type": savings_by_type,
            "return_on_effort": (
                total_estimated_savings / len(recommendations) if recommendations else 0
            ),
        }

    async def _forecast_demand(self, **kwargs) -> Dict[str, Any]:
        """
        Forecast demand for inventory items using multiple forecasting methods.

        This method implements comprehensive demand forecasting including:
        - Historical trend analysis
        - Seasonal adjustment
        - Moving average smoothing
        - Lead time consideration
        - Confidence intervals

        Args:
            item_ids: List of item IDs to forecast (if None, forecasts all items)
            horizon_days: Forecast horizon in days (default: 30)
            method: Forecasting method ('auto', 'trend', 'moving_average', 'seasonal')
            include_confidence_intervals: Whether to include confidence intervals

        Returns:
            Dictionary containing demand forecasts and metadata
        """
        try:
            # Parse parameters
            item_ids = kwargs.get("item_ids")
            if not item_ids:
                # Forecast for all items with reorder points
                item_ids = list(self.reorder_points.keys())

            horizon_days = kwargs.get("horizon_days", 30)
            method = kwargs.get("method", "auto")
            include_confidence = kwargs.get("include_confidence_intervals", True)

            _msg = (
                f"Starting demand forecast for {len(item_ids)} items, "
                f"horizon: {horizon_days} days"
            )
            logger.info(_msg)

            start_time = datetime.now()
            forecasts = {}
            forecast_errors = []

            # Process each item
            for item_id in item_ids:
                try:
                    # Get historical demand data
                    historical_demand = await self._get_historical_demand(item_id)

                    # Calculate forecast based on method
                    if method == "auto":
                        # Select best method based on data characteristics
                        forecast_method = self._select_forecast_method(
                            historical_demand
                        )
                    else:
                        forecast_method = method

                    # Generate forecast
                    forecast_result = await self._calculate_demand_forecast(
                        item_id,
                        historical_demand,
                        horizon_days,
                        forecast_method,
                        include_confidence,
                    )

                    forecasts[item_id] = forecast_result

                except Exception as e:
                    logger.warning(f"Failed to forecast demand for {item_id}: {e}")
                    forecast_errors.append({"item_id": item_id, "error": str(e)})

            # Calculate aggregate statistics
            total_forecasted_demand = sum(
                f.get("forecasted_demand", 0) for f in forecasts.values()
            )

            avg_confidence = (
                sum(f.get("confidence_level", 0) for f in forecasts.values())
                / len(forecasts)
                if forecasts
                else 0
            )

            # Identify high-demand items
            high_demand_items = [
                {"item_id": item_id, "forecast": f["forecasted_demand"]}
                for item_id, f in forecasts.items()
                if f.get("forecasted_demand", 0) > f.get("forecasted_demand", 0) * 1.5
            ]
            high_demand_items.sort(key=lambda x: x["forecast"], reverse=True)

            # Generate procurement recommendations based on forecasts
            procurement_recommendations = []
            for item_id, forecast in forecasts.items():
                current_stock_result = await self._check_inventory(item_ids=[item_id])
                if current_stock_result.get("success"):
                    item_data = current_stock_result["data"]["items"].get(item_id, {})
                    current_stock = item_data.get("total_quantity_available", 0)
                    on_order = item_data.get("total_quantity_on_order", 0)

                    forecasted = forecast["forecasted_demand"]
                    reorder_point = self.reorder_points.get(item_id, 0)

                    # Calculate if reorder needed
                    available_for_period = current_stock + on_order
                    if available_for_period < forecasted:
                        shortage = forecasted - available_for_period
                        procurement_recommendations.append(
                            {
                                "item_id": item_id,
                                "current_stock": current_stock,
                                "on_order": on_order,
                                "forecasted_demand": forecasted,
                                "shortage": shortage,
                                "recommended_order": int(shortage * 1.2),  # 20% buffer
                                "urgency": (
                                    "high"
                                    if current_stock < reorder_point
                                    else "medium"
                                ),
                            }
                        )

            execution_time = (datetime.now() - start_time).total_seconds()

            return {
                "success": True,
                "data": {
                    "forecasts": forecasts,
                    "summary": {
                        "total_items_forecasted": len(forecasts),
                        "forecast_horizon_days": horizon_days,
                        "total_forecasted_demand": round(total_forecasted_demand, 2),
                        "average_confidence_level": round(avg_confidence, 2),
                        "forecast_method": method,
                        "high_demand_items": len(high_demand_items),
                        "high_demand_items_details": high_demand_items[:5],
                    },
                    "procurement_recommendations": procurement_recommendations,
                    "errors": forecast_errors,
                    "metadata": {
                        "forecast_date": datetime.now().isoformat(),
                        "execution_time_seconds": round(execution_time, 2),
                        "data_quality": (
                            "simulated" if not self.inventory_source else "actual"
                        ),
                    },
                },
            }

        except Exception as e:
            logger.error(f"Demand forecasting failed: {e}", exc_info=True)
            return {"success": False, "error": f"Failed to forecast demand: {str(e)}"}

    async def _get_historical_demand(
        self, item_id: str, days: int = 90
    ) -> List[Dict[str, Any]]:
        """
        Get historical demand data for an item.

        In production, this would query transaction history from ERP/WMS.
        For development, generates realistic simulated data.
        """
        if self.inventory_source and hasattr(
            self.inventory_source, "get_demand_history"
        ):
            try:
                if asyncio.iscoroutinefunction(
                    self.inventory_source.get_demand_history
                ):
                    return await self.inventory_source.get_demand_history(item_id, days)
                else:
                    return self.inventory_source.get_demand_history(item_id, days)
            except Exception as e:
                logger.warning(f"Failed to get historical demand from source: {e}")

        # Generate simulated historical demand
        return self._generate_simulated_demand_history(item_id, days)

    def _generate_simulated_demand_history(
        self, item_id: str, days: int
    ) -> List[Dict[str, Any]]:
        """Generate realistic simulated demand history."""

        # Base demand varies by item type
        if any(x in item_id for x in ["BOLT", "NUT", "RIVET", "WASHER"]):
            base_demand = random.randint(20, 50)  # High-volume items
            volatility = 0.3
        elif any(x in item_id for x in ["GASKET", "O-RING", "SEAL"]):
            base_demand = random.randint(10, 25)
            volatility = 0.4
        elif any(x in item_id for x in ["IN-718", "TI-6AL-4V"]):
            base_demand = random.randint(5, 15)
            volatility = 0.5
        else:
            base_demand = random.randint(3, 10)
            volatility = 0.6

        history = []
        current_date = datetime.now() - timedelta(days=days)

        for day in range(days):
            date = current_date + timedelta(days=day)

            # Add trend (slight growth over time)
            trend = 1 + (day / days) * 0.1

            # Add seasonality (higher demand in certain months)
            month = date.month
            if month in [6, 7, 8]:  # Summer peak
                seasonal = 1.3
            elif month in [11, 12]:  # Year-end peak
                seasonal = 1.2
            elif month in [1, 2]:  # Winter low
                seasonal = 0.8
            else:
                seasonal = 1.0

            # Add random variation
            random_factor = random.uniform(1 - volatility, 1 + volatility)

            # Calculate daily demand
            daily_demand = max(0, int(base_demand * trend * seasonal * random_factor))

            history.append({"date": date.strftime("%Y-%m-%d"), "demand": daily_demand})

        return history

    def _select_forecast_method(self, historical_demand: List[Dict[str, Any]]) -> str:
        """Select optimal forecasting method based on data characteristics."""
        if len(historical_demand) < 30:
            return "moving_average"

        # Calculate coefficient of variation
        demands = [d["demand"] for d in historical_demand]
        avg_demand = sum(demands) / len(demands)
        std_demand = (sum((d - avg_demand) ** 2 for d in demands) / len(demands)) ** 0.5
        cv = std_demand / avg_demand if avg_demand > 0 else 0

        # High variation suggests seasonal method
        if cv > 0.5:
            return "seasonal"
        # Moderate variation suggests trend method
        elif cv > 0.3:
            return "trend"
        # Low variation suggests moving average
        else:
            return "moving_average"

    async def _calculate_demand_forecast(
        self,
        item_id: str,
        historical_demand: List[Dict[str, Any]],
        horizon_days: int,
        method: str,
        include_confidence: bool,
    ) -> Dict[str, Any]:
        """Calculate demand forecast using specified method."""
        demands = [d["demand"] for d in historical_demand]

        if not demands:
            return {
                "forecasted_demand": 0,
                "confidence_level": 0,
                "method": method,
                "error": "No historical data available",
            }

        # Calculate forecast based on method
        if method == "moving_average":
            forecast = self._forecast_moving_average(demands, horizon_days)
        elif method == "trend":
            forecast = self._forecast_with_trend(demands, horizon_days)
        elif method == "seasonal":
            forecast = self._forecast_seasonal(demands, horizon_days)
        else:
            forecast = self._forecast_moving_average(demands, horizon_days)

        # Calculate confidence level
        confidence = self._calculate_forecast_confidence(demands, forecast)

        result = {
            "forecasted_demand": round(forecast, 2),
            "daily_average": round(forecast / horizon_days, 2),
            "confidence_level": round(confidence, 2),
            "method": method,
            "historical_average": round(sum(demands) / len(demands), 2),
            "forecast_horizon_days": horizon_days,
        }

        # Add confidence intervals if requested
        if include_confidence:
            std_dev = (
                sum((d - result["historical_average"]) ** 2 for d in demands)
                / len(demands)
            ) ** 0.5
            result["confidence_intervals"] = {
                "lower_bound": max(0, round(forecast - 1.96 * std_dev, 2)),
                "upper_bound": round(forecast + 1.96 * std_dev, 2),
                "confidence_level": 95,
            }

        return result

    def _forecast_moving_average(
        self, demands: List[float], horizon_days: int
    ) -> float:
        """Simple moving average forecast."""
        # Use last 30 days or all available data
        window = min(30, len(demands))
        recent_avg = sum(demands[-window:]) / window
        return recent_avg * (horizon_days / 30)

    def _forecast_with_trend(self, demands: List[float], horizon_days: int) -> float:
        """Forecast with linear trend."""
        n = len(demands)
        if n < 2:
            return demands[0] * (horizon_days / 30)

        # Calculate trend using simple linear regression
        x_mean = n / 2
        y_mean = sum(demands) / n

        numerator = sum((i - x_mean) * (demands[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))

        slope = numerator / denominator if denominator != 0 else 0
        intercept = y_mean - slope * x_mean

        # Project forward
        future_point = n + horizon_days
        forecasted = intercept + slope * future_point

        return max(0, forecasted)

    def _forecast_seasonal(self, demands: List[float], horizon_days: int) -> float:
        """Forecast with seasonal adjustment."""
        # Calculate base forecast
        base = sum(demands) / len(demands)

        # Apply seasonal factor based on current month
        current_month = datetime.now().month
        if current_month in [6, 7, 8]:
            seasonal_factor = 1.3
        elif current_month in [11, 12]:
            seasonal_factor = 1.2
        elif current_month in [1, 2]:
            seasonal_factor = 0.8
        else:
            seasonal_factor = 1.0

        return base * seasonal_factor * (horizon_days / 30)

    def _calculate_forecast_confidence(
        self, historical: List[float], forecast: float
    ) -> float:
        """Calculate confidence level for forecast."""
        if not historical:
            return 0.0

        # Calculate mean absolute percentage error (MAPE)
        avg = sum(historical) / len(historical)
        if avg == 0:
            return 0.5

        # Calculate variation coefficient
        std_dev = (sum((d - avg) ** 2 for d in historical) / len(historical)) ** 0.5
        cv = std_dev / avg

        # Higher variation = lower confidence
        confidence = max(0.3, min(0.95, 1 - cv))

        return confidence

    async def _generate_reorder_recommendations(self, **kwargs) -> Dict[str, Any]:
        """Generate reorder recommendations."""
        item_ids = kwargs.get("item_ids")

        if not item_ids:
            # Check all items
            item_ids = list(self.reorder_points.keys())

        recommendations = []
        for item_id in item_ids:
            # Get current stock
            check_result = await self._check_inventory(item_ids=[item_id])
            if check_result.get("success"):
                item_data = check_result["data"]["items"].get(item_id)
                if item_data:
                    current_quantity = item_data["total_quantity_available"]
                    reorder_point = self.reorder_points.get(item_id, 0)

                    if current_quantity <= reorder_point:
                        order_quantity = max(
                            self.safety_stock_levels.get(item_id, 0) * 2
                            - current_quantity,
                            10,  # Minimum order
                        )

                        recommendations.append(
                            {
                                "item_id": item_id,
                                "current_stock": current_quantity,
                                "reorder_point": reorder_point,
                                "suggested_order_quantity": order_quantity,
                                "priority": (
                                    "high"
                                    if current_quantity
                                    <= self.safety_stock_levels.get(item_id, 0)
                                    else "medium"
                                ),
                                "reason": "Stock below reorder point",
                            }
                        )

        return {
            "success": True,
            "data": {
                "recommendations": recommendations,
                "total_recommendations": len(recommendations),
                "high_priority": sum(
                    1 for r in recommendations if r["priority"] == "high"
                ),
            },
        }

    async def _handle_custom_inventory_task(
        self, task: str, **kwargs
    ) -> Dict[str, Any]:
        """Handle custom inventory tasks."""
        # Use Semantic Kernel for custom tasks
        try:
            # Create a function for this specific task
            @kernel_function(name=task, description=f"Custom inventory task: {task}")
            async def custom_inventory_function(input: str) -> str:
                return f"Executed custom inventory task: {task} with input: {input}"

            # Add to kernel and execute
            self.kernel.add_function(
                plugin_name="inventory_custom_tasks", function=custom_inventory_function
            )

            result = await custom_inventory_function(kwargs.get("input", ""))

            return {"success": True, "task": task, "result": result}

        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to execute custom inventory task: {str(e)}",
            }
