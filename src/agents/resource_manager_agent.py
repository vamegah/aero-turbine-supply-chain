# src/agents/resource_manager_agent.py
"""
Resource Manager Agent for resource validation against test runs and constraints.
Manages and validates resources, ensuring compliance with operational constraints.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function

from ..data_models.schemas import Constraint, TestResult
from ..data_models.resource import Resource, ResourceRequirement, ResourceAllocation
from .base_agent import AgentConfig, BaseAgent

logger = logging.getLogger(__name__)


class ResourceType(Enum):
    """Types of resources managed."""

    MATERIAL = "material"
    EQUIPMENT = "equipment"
    LABOR = "labor"
    FINANCIAL = "financial"
    COMPUTATIONAL = "computational"
    STORAGE = "storage"


class ConstraintType(Enum):
    """Types of constraints."""

    CAPACITY = "capacity"
    TIME = "time"
    BUDGET = "budget"
    QUALITY = "quality"
    REGULATORY = "regulatory"
    TECHNICAL = "technical"


@dataclass
class ResourceRequirement:
    """Resource requirement specification."""

    resource_type: ResourceType
    resource_id: str
    quantity: float
    duration_hours: float = 1.0
    start_time: Optional[str] = None
    priority: str = "medium"
    constraints: List[Constraint] = field(default_factory=list)


class ResourceManagerAgent(BaseAgent):
    """
    Resource Manager Agent specialized in resource validation and management.
    Validates resources against test runs and operational constraints.
    """

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        kernel: Optional[Kernel] = None,
        resource_database: Optional[Any] = None,
        test_database: Optional[Any] = None,
        **kwargs,
    ):
        super().__init__(config, kernel, **kwargs)

        # Resource and test databases
        self.resource_database = resource_database
        self.test_database = test_database

        # Resource inventory
        self.resource_inventory = self._load_resource_inventory()

        # Resource constraints
        self.constraints = self._load_constraints()

        # Test run history
        self.test_history: Dict[str, List[TestResult]] = {}

        # Allocation history
        self.allocation_history: Dict[str, List[ResourceAllocation]] = {}

        # Optimization parameters
        self.optimization_weights = {
            "cost": 0.35,
            "time": 0.25,
            "quality": 0.20,
            "risk": 0.10,
            "utilization": 0.10,
        }

        logger.info(
            "ResourceManagerAgent initialized with comprehensive resource management"
        )

    def _load_resource_inventory(self) -> Dict[str, Resource]:
        """Load initial resource inventory."""
        return {
            "MAT-001": Resource(
                id="MAT-001",
                name="Inconel 718 Superalloy",
                type=ResourceType.MATERIAL,
                quantity=1000.0,  # kg
                unit="kg",
                cost_per_unit=150.0,
                lead_time_days=14,
                quality_grade="aerospace",
                constraints=[
                    Constraint(
                        type=ConstraintType.CAPACITY,
                        value=2000.0,
                        unit="kg",
                        description="Maximum monthly capacity",
                    )
                ],
            ),
            "MAT-002": Resource(
                id="MAT-002",
                name="Titanium 6Al-4V",
                type=ResourceType.MATERIAL,
                quantity=2000.0,
                unit="kg",
                cost_per_unit=120.0,
                lead_time_days=10,
                quality_grade="aerospace",
                constraints=[
                    Constraint(
                        type=ConstraintType.CAPACITY,
                        value=5000.0,
                        unit="kg",
                        description="Maximum monthly capacity",
                    )
                ],
            ),
            "EQP-001": Resource(
                id="EQP-001",
                name="5-Axis CNC Machine",
                type=ResourceType.EQUIPMENT,
                quantity=3.0,
                unit="machines",
                cost_per_unit=500.0,  # per hour
                lead_time_days=0,
                quality_grade="precision",
                constraints=[
                    Constraint(
                        type=ConstraintType.CAPACITY,
                        value=720.0,  # hours per month
                        unit="hours",
                        description="Monthly operating hours",
                    )
                ],
            ),
            "LAB-001": Resource(
                id="LAB-001",
                name="CNC Machinists",
                type=ResourceType.LABOR,
                quantity=10.0,
                unit="persons",
                cost_per_unit=75.0,  # per hour
                lead_time_days=0,
                quality_grade="certified",
                constraints=[
                    Constraint(
                        type=ConstraintType.CAPACITY,
                        value=160.0,  # hours per person per month
                        unit="hours",
                        description="Monthly working hours per person",
                    )
                ],
            ),
            "FIN-001": Resource(
                id="FIN-001",
                name="Project Budget",
                type=ResourceType.FINANCIAL,
                quantity=500000.0,
                unit="USD",
                cost_per_unit=1.0,
                lead_time_days=0,
                quality_grade="allocated",
                constraints=[
                    Constraint(
                        type=ConstraintType.BUDGET,
                        value=500000.0,
                        unit="USD",
                        description="Total project budget",
                    )
                ],
            ),
        }

    def _load_constraints(self) -> Dict[str, List[Constraint]]:
        """Load operational constraints."""
        return {
            "production_capacity": [
                Constraint(
                    type=ConstraintType.CAPACITY,
                    value=10000.0,
                    unit="units",
                    description="Monthly production capacity",
                )
            ],
            "quality_standards": [
                Constraint(
                    type=ConstraintType.QUALITY,
                    value=0.99,
                    unit="acceptance_rate",
                    description="Minimum quality acceptance rate",
                )
            ],
            "regulatory_compliance": [
                Constraint(
                    type=ConstraintType.REGULATORY,
                    value=True,
                    unit="compliance_status",
                    description="Must comply with aerospace regulations",
                )
            ],
            "timeline": [
                Constraint(
                    type=ConstraintType.TIME,
                    value=90.0,
                    unit="days",
                    description="Maximum project duration",
                )
            ],
        }

    async def _execute_internal(self, task: str, **kwargs) -> Dict[str, Any]:
        """
        Execute resource management tasks.

        Args:
            task: Resource management task
            **kwargs: Additional parameters

        Returns:
            Resource management result
        """
        if task.startswith("validate_resources"):
            return await self._validate_resources(**kwargs)
        elif task.startswith("allocate_resources"):
            return await self._allocate_resources(**kwargs)
        elif task.startswith("optimize_allocation"):
            return await self._optimize_allocation(**kwargs)
        elif task.startswith("check_constraints"):
            return await self._check_constraints(**kwargs)
        elif task.startswith("validate_against_tests"):
            return await self._validate_against_tests(**kwargs)
        elif task.startswith("monitor_utilization"):
            return await self._monitor_utilization(**kwargs)
        else:
            return await self._handle_custom_resource_task(task, **kwargs)

    async def _validate_resources(self, **kwargs) -> Dict[str, Any]:
        """
        Validate resources against requirements and constraints.

        Args:
            requirements: Resource requirements
            project_id: Project identifier
            validation_type: Type of validation to perform

        Returns:
            Resource validation results
        """
        requirements = kwargs.get("requirements", [])
        project_id = kwargs.get("project_id", "default")
        validation_type = kwargs.get("validation_type", "comprehensive")

        if not requirements:
            return {"success": False, "error": "No requirements provided"}

        logger.info(f"Validating resources for project {project_id}")

        validation_results = []
        all_valid = True

        for requirement in requirements:
            # Convert dict to ResourceRequirement if needed
            if isinstance(requirement, dict):
                requirement = await self._dict_to_requirement(requirement)

            # Validate the requirement
            result = await self._validate_single_requirement(
                requirement, project_id, validation_type
            )
            validation_results.append(result)

            if not result.get("valid", False):
                all_valid = False

        # Validate overall constraints
        overall_validation = await self._validate_overall_constraints(
            requirements, project_id
        )

        # Calculate validation score
        validation_score = await self._calculate_validation_score(validation_results)

        return {
            "success": True,
            "data": {
                "project_id": project_id,
                "all_valid": all_valid,
                "validation_score": validation_score,
                "individual_validations": validation_results,
                "overall_validation": overall_validation,
                "requirements_count": len(requirements),
                "valid_requirements": sum(
                    1 for r in validation_results if r.get("valid", False)
                ),
            },
            "metadata": {
                "validation_type": validation_type,
                "validated_at": datetime.now().isoformat(),
                "validator": self.config.name,
            },
        }

    async def _validate_single_requirement(
        self, requirement: ResourceRequirement, project_id: str, validation_type: str
    ) -> Dict[str, Any]:
        """
        Validate a single resource requirement.

        Args:
            requirement: Resource requirement
            project_id: Project identifier
            validation_type: Type of validation

        Returns:
            Validation result
        """
        resource_id = requirement.resource_id

        # Check if resource exists
        if resource_id not in self.resource_inventory:
            return {
                "requirement_id": resource_id,
                "valid": False,
                "error": f"Resource not found: {resource_id}",
                "severity": "high",
                "details": {"resource_id": resource_id},
            }

        resource = self.resource_inventory[resource_id]

        # Perform validation based on type
        validation_checks = []

        if validation_type in ["comprehensive", "availability"]:
            availability_check = await self._check_availability(
                resource, requirement.quantity
            )
            validation_checks.append(availability_check)

        if validation_type in ["comprehensive", "constraints"]:
            constraint_check = await self._check_constraints_single(
                resource, requirement
            )
            validation_checks.append(constraint_check)

        if validation_type in ["comprehensive", "test_history"]:
            test_check = await self._check_test_history(resource, requirement)
            validation_checks.append(test_check)

        if validation_type in ["comprehensive", "quality"]:
            quality_check = await self._check_quality(resource, requirement)
            validation_checks.append(quality_check)

        # Determine overall validity
        all_passed = all(check.get("passed", False) for check in validation_checks)

        # Generate recommendations
        recommendations = []
        if not all_passed:
            for check in validation_checks:
                if not check.get("passed", False):
                    recommendations.append(
                        check.get("recommendation", "Review requirement")
                    )

        return {
            "requirement_id": resource_id,
            "resource_name": resource.name,
            "resource_type": resource.type.value,
            "valid": all_passed,
            "validation_checks": validation_checks,
            "passed_checks": sum(
                1 for c in validation_checks if c.get("passed", False)
            ),
            "failed_checks": sum(
                1 for c in validation_checks if not c.get("passed", False)
            ),
            "recommendations": recommendations,
            "estimated_cost": resource.cost_per_unit
            * requirement.quantity
            * requirement.duration_hours,
            "timeline_impact": await self._calculate_timeline_impact(
                resource, requirement
            ),
        }

    async def _check_availability(
        self, resource: Resource, required_quantity: float
    ) -> Dict[str, Any]:
        """Check resource availability."""
        available_quantity = resource.quantity

        # Check current allocations
        current_allocations = await self._get_current_allocations(resource.id)
        allocated_quantity = sum(alloc.quantity for alloc in current_allocations)

        actually_available = available_quantity - allocated_quantity
        sufficient = actually_available >= required_quantity

        shortage = max(0, required_quantity - actually_available)
        utilization_rate = (
            allocated_quantity / available_quantity if available_quantity > 0 else 0
        )
        if not sufficient:
            recommendation = f"Increase inventory by {shortage} {resource.unit}"
        else:
            recommendation = None

        return {
            "check_type": "availability",
            "passed": sufficient,
            "available_quantity": actually_available,
            "required_quantity": required_quantity,
            "shortage": shortage,
            "utilization_rate": utilization_rate,
            "recommendation": recommendation,
        }

    async def _check_constraints_single(
        self, resource: Resource, requirement: ResourceRequirement
    ) -> Dict[str, Any]:
        """Check constraints for a single resource."""
        passed = True
        constraint_violations = []

        # Check resource-specific constraints
        for constraint in resource.constraints:
            if constraint.type == ConstraintType.CAPACITY:
                # Check capacity constraint
                total_required = requirement.quantity * requirement.duration_hours
                if total_required > constraint.value:
                    passed = False
                    constraint_violations.append(
                        {
                            "constraint_type": "capacity",
                            "limit": constraint.value,
                            "required": total_required,
                            "unit": constraint.unit,
                            "description": constraint.description,
                        }
                    )

        # Check requirement-specific constraints
        for constraint in requirement.constraints:
            check_result = await self._evaluate_constraint(
                constraint, resource, requirement
            )
            if not check_result.get("passed", True):
                passed = False
                constraint_violations.append(check_result.get("violation", {}))

        return {
            "check_type": "constraints",
            "passed": passed,
            "constraint_violations": constraint_violations,
            "total_constraints_checked": len(resource.constraints)
            + len(requirement.constraints),
            "recommendation": (
                "Adjust requirements or find alternative resources"
                if constraint_violations
                else None
            ),
        }

    async def _check_test_history(
        self, resource: Resource, requirement: ResourceRequirement
    ) -> Dict[str, Any]:
        """Check resource performance against test history."""
        test_results = self.test_history.get(resource.id, [])

        if not test_results:
            return {
                "check_type": "test_history",
                "passed": True,  # Pass if no test history
                "test_count": 0,
                "message": "No test history available",
                "recommendation": "Consider running validation tests",
            }

        # Analyze test results
        recent_tests = [
            t
            for t in test_results
            if datetime.now() - datetime.fromisoformat(t.timestamp) < timedelta(days=90)
        ]

        if not recent_tests:
            return {
                "check_type": "test_history",
                "passed": False,
                "test_count": len(test_results),
                "message": "No recent test results (last 90 days)",
                "recommendation": "Run updated validation tests",
            }

        # Calculate success rate
        successful_tests = [t for t in recent_tests if t.success]
        success_rate = len(successful_tests) / len(recent_tests) if recent_tests else 0

        # Check against quality threshold
        quality_threshold = 0.95  # 95% success rate required
        passed = success_rate >= quality_threshold

        return {
            "check_type": "test_history",
            "passed": passed,
            "test_count": len(recent_tests),
            "success_rate": success_rate,
            "quality_threshold": quality_threshold,
            "recent_tests": (
                [t.dict() for t in recent_tests[:3]]
                if hasattr(recent_tests[0], "dict")
                else recent_tests[:3]
            ),
            "recommendation": (
                f"Improve resource quality, current success rate: {success_rate:.1%}"
                if not passed
                else None
            ),
        }

    async def _check_quality(
        self, resource: Resource, requirement: ResourceRequirement
    ) -> Dict[str, Any]:
        """Check resource quality against requirements."""
        passed = True
        quality_issues = []

        # Check quality grade
        if requirement.priority == "high":
            if resource.quality_grade != "aerospace":
                passed = False
                quality_issues.append(
                    {
                        "issue": "Insufficient quality grade",
                        "required": "aerospace",
                        "actual": resource.quality_grade,
                    }
                )

        # Check for quality certifications
        if hasattr(resource, "certifications"):
            required_certs = (
                ["ISO9001", "AS9100"] if requirement.priority == "high" else ["ISO9001"]
            )
            missing_certs = [
                cert for cert in required_certs if cert not in resource.certifications
            ]
            if missing_certs:
                passed = False
                quality_issues.append(
                    {"issue": "Missing certifications", "missing": missing_certs}
                )

        return {
            "check_type": "quality",
            "passed": passed,
            "quality_issues": quality_issues,
            "resource_quality_grade": resource.quality_grade,
            "requirement_priority": requirement.priority,
            "recommendation": (
                "Upgrade resource quality or select alternative"
                if quality_issues
                else None
            ),
        }

    async def _calculate_timeline_impact(
        self, resource: Resource, requirement: ResourceRequirement
    ) -> Dict[str, Any]:
        """Calculate timeline impact of resource availability."""
        lead_time_days = resource.lead_time_days

        if requirement.start_time:
            try:
                start_date = datetime.fromisoformat(
                    requirement.start_time.replace("Z", "+00:00")
                )
                available_date = start_date + timedelta(days=lead_time_days)

                return {
                    "lead_time_days": lead_time_days,
                    "available_date": available_date.isoformat(),
                    "on_time": available_date
                    <= start_date + timedelta(days=requirement.duration_hours / 24),
                }
            except ValueError:
                pass

        return {
            "lead_time_days": lead_time_days,
            "estimated_delay_days": lead_time_days,
        }

    async def _validate_overall_constraints(
        self, requirements: List[ResourceRequirement], project_id: str
    ) -> Dict[str, Any]:
        """Validate overall project constraints."""
        constraint_checks = []

        # Check budget constraint
        total_cost = 0
        for req in requirements:
            resource = self.resource_inventory.get(req.resource_id)
            if resource:
                total_cost += resource.cost_per_unit * req.quantity * req.duration_hours

        budget_constraint = self.constraints.get("production_capacity", [])
        budget_limit = next(
            (c.value for c in budget_constraint if c.type == ConstraintType.BUDGET),
            float("inf"),
        )

        budget_check = {
            "constraint_type": "budget",
            "limit": budget_limit,
            "actual": total_cost,
            "within_limit": total_cost <= budget_limit,
            "excess": max(0, total_cost - budget_limit),
        }
        constraint_checks.append(budget_check)

        # Check timeline constraint
        max_duration = 0
        for req in requirements:
            resource = self.resource_inventory.get(req.resource_id)
            if resource:
                duration = req.duration_hours + (resource.lead_time_days * 24)
                max_duration = max(max_duration, duration)

        timeline_constraint = self.constraints.get("timeline", [])
        timeline_limit = next(
            (c.value for c in timeline_constraint if c.type == ConstraintType.TIME),
            90.0,  # default 90 days
        )

        timeline_check = {
            "constraint_type": "timeline",
            "limit_days": timeline_limit,
            "estimated_days": max_duration / 24,
            "within_limit": (max_duration / 24) <= timeline_limit,
            "excess_days": max(0, (max_duration / 24) - timeline_limit),
        }
        constraint_checks.append(timeline_check)

        # Determine overall constraint compliance
        all_within_limits = all(
            check.get("within_limit", False) for check in constraint_checks
        )

        return {
            "constraint_checks": constraint_checks,
            "all_constraints_satisfied": all_within_limits,
            "total_cost": total_cost,
            "max_duration_days": max_duration / 24,
            "recommendations": [
                f"Reduce budget by ${check['excess']:,.2f}"
                for check in constraint_checks
                if not check.get("within_limit", False) and "excess" in check
            ],
        }

    async def _calculate_validation_score(
        self, validation_results: List[Dict[str, Any]]
    ) -> float:
        """Calculate overall validation score."""
        if not validation_results:
            return 100.0

        total_score = 0
        for result in validation_results:
            if result.get("valid", False):
                # Score based on passed checks
                passed_checks = result.get("passed_checks", 0)
                total_checks = result.get("passed_checks", 0) + result.get(
                    "failed_checks", 0
                )
                if total_checks > 0:
                    total_score += (passed_checks / total_checks) * 100

        return (total_score / len(validation_results)) if validation_results else 0

    async def _allocate_resources(self, **kwargs) -> Dict[str, Any]:
        """
        Allocate resources based on validated requirements.

        Args:
            requirements: Resource requirements
            project_id: Project identifier
            allocation_strategy: Strategy for allocation
            optimize: Whether to optimize allocation

        Returns:
            Resource allocation results
        """
        requirements = kwargs.get("requirements", [])
        project_id = kwargs.get("project_id", "default")
        allocation_strategy = kwargs.get("allocation_strategy", "first_fit")
        optimize = kwargs.get("optimize", False)

        if not requirements:
            return {"success": False, "error": "No requirements provided"}

        logger.info(f"Allocating resources for project {project_id}")

        # Validate requirements first
        validation_result = await self._validate_resources(
            requirements=requirements,
            project_id=project_id,
            validation_type="comprehensive",
        )

        if not validation_result.get("data", {}).get("all_valid", False):
            return {
                "success": False,
                "error": "Resource validation failed",
                "validation_details": validation_result,
            }

        # Allocate resources
        allocations = []
        for requirement in requirements:
            if isinstance(requirement, dict):
                requirement = await self._dict_to_requirement(requirement)

            allocation = await self._allocate_single_resource(
                requirement, project_id, allocation_strategy
            )
            allocations.append(allocation)

            # Update resource inventory
            await self._update_resource_inventory(allocation)

            # Store allocation history
            await self._store_allocation_history(project_id, allocation)

        # Optimize allocations if requested
        if optimize and len(allocations) > 1:
            allocations = await self._optimize_allocations(allocations, project_id)

        # Calculate allocation metrics
        allocation_metrics = await self._calculate_allocation_metrics(allocations)

        return {
            "success": True,
            "data": {
                "project_id": project_id,
                "allocations": [
                    alloc.dict() for alloc in allocations if hasattr(alloc, "dict")
                ],
                "allocation_metrics": allocation_metrics,
                "total_resources_allocated": len(allocations),
                "total_cost": allocation_metrics.get("total_cost", 0),
                "validation_summary": validation_result.get("data", {}),
            },
            "metadata": {
                "allocation_strategy": allocation_strategy,
                "optimized": optimize,
                "allocated_at": datetime.now().isoformat(),
                "allocator": self.config.name,
            },
        }

    async def _allocate_single_resource(
        self, requirement: ResourceRequirement, project_id: str, strategy: str
    ) -> ResourceAllocation:
        """
        Allocate a single resource.

        Args:
            requirement: Resource requirement
            project_id: Project identifier
            strategy: Allocation strategy

        Returns:
            Resource allocation
        """
        resource = self.resource_inventory.get(requirement.resource_id)

        if not resource:
            raise ValueError(f"Resource not found: {requirement.resource_id}")

        # Calculate allocation details based on strategy
        if strategy == "first_fit":
            # Allocate from available inventory
            allocated_quantity = requirement.quantity
        elif strategy == "best_fit":
            # Allocate to minimize waste
            allocated_quantity = await self._calculate_best_fit(
                resource, requirement.quantity
            )
        elif strategy == "worst_fit":
            # Allocate to maximize future flexibility
            allocated_quantity = await self._calculate_worst_fit(
                resource, requirement.quantity
            )
        else:
            allocated_quantity = requirement.quantity

        # Create allocation
        allocation = ResourceAllocation(
            project_id=project_id,
            resource_id=requirement.resource_id,
            resource_name=resource.name,
            quantity=allocated_quantity,
            allocation_date=datetime.now().isoformat(),
            duration_hours=requirement.duration_hours,
            start_time=requirement.start_time or datetime.now().isoformat(),
            priority=requirement.priority,
            cost=resource.cost_per_unit
            * allocated_quantity
            * requirement.duration_hours,
            status="allocated",
            constraints=requirement.constraints,
            metadata={
                "allocation_strategy": strategy,
                "original_requirement": requirement.quantity,
                "utilization_rate": (
                    allocated_quantity / resource.quantity
                    if resource.quantity > 0
                    else 1.0
                ),
            },
        )

        return allocation

    async def _calculate_best_fit(
        self, resource: Resource, required_quantity: float
    ) -> float:
        """Calculate best fit allocation to minimize waste."""
        # Check current allocations
        current_allocations = await self._get_current_allocations(resource.id)
        allocated_quantity = sum(alloc.quantity for alloc in current_allocations)
        available_quantity = resource.quantity - allocated_quantity

        # Try to allocate exactly required quantity
        if available_quantity >= required_quantity:
            return required_quantity
        else:
            # Allocate as much as possible
            return available_quantity

    async def _calculate_worst_fit(
        self, resource: Resource, required_quantity: float
    ) -> float:
        """Calculate worst fit allocation to maximize future flexibility."""
        # For worst fit, we allocate in large chunks to free up smaller chunks
        return required_quantity  # Simplified implementation

    async def _update_resource_inventory(self, allocation: ResourceAllocation):
        """Update resource inventory after allocation."""
        resource_id = allocation.resource_id
        if resource_id in self.resource_inventory:
            resource = self.resource_inventory[resource_id]
            # Note: In production, this would track allocations separately
            # For now, we'll just log the allocation
            _alloc_msg = (
                f"Allocated {allocation.quantity} of {resource.name} to "
                f"project {allocation.project_id}"
            )
            logger.debug(_alloc_msg)

    async def _store_allocation_history(
        self, project_id: str, allocation: ResourceAllocation
    ):
        """Store allocation in history."""
        if project_id not in self.allocation_history:
            self.allocation_history[project_id] = []

        self.allocation_history[project_id].append(allocation)

        # Keep only last 100 allocations per project
        if len(self.allocation_history[project_id]) > 100:
            self.allocation_history[project_id] = self.allocation_history[project_id][
                -100:
            ]

    async def _optimize_allocations(
        self, allocations: List[ResourceAllocation], project_id: str
    ) -> List[ResourceAllocation]:
        """
        Optimize resource allocations.

        Args:
            allocations: Current allocations
            project_id: Project identifier

        Returns:
            Optimized allocations
        """
        logger.info(f"Optimizing allocations for project {project_id}")

        # Simple optimization: sort by cost and try to reduce
        allocations.sort(key=lambda x: x.cost, reverse=True)

        optimized_allocations = []
        for allocation in allocations:
            # Try to find cheaper alternatives
            alternative = await self._find_cheaper_alternative(allocation)
            if alternative and alternative.cost < allocation.cost:
                optimized_allocations.append(alternative)
                _opt_msg = (
                    f"Optimized: Replaced {allocation.resource_name} with "
                    f"{alternative.resource_name}"
                )
                logger.debug(_opt_msg)
            else:
                optimized_allocations.append(allocation)

        # Recalculate total cost
        total_original_cost = sum(a.cost for a in allocations)
        total_optimized_cost = sum(a.cost for a in optimized_allocations)
        cost_savings = total_original_cost - total_optimized_cost

        savings_percentage = (
            (cost_savings / total_original_cost * 100) if total_original_cost > 0 else 0
        )
        logger.info(
            f"Optimization saved ${cost_savings:,.2f} ({savings_percentage:.1f}%)"
        )

        return optimized_allocations

    async def _find_cheaper_alternative(
        self, allocation: ResourceAllocation
    ) -> Optional[ResourceAllocation]:
        """Find cheaper alternative for an allocation."""
        resource_id = allocation.resource_id
        current_resource = self.resource_inventory.get(resource_id)

        if not current_resource:
            return None

        # Look for alternative resources of same type
        alternatives = [
            r
            for r in self.resource_inventory.values()
            if r.type == current_resource.type
            and r.id != resource_id
            and r.cost_per_unit < current_resource.cost_per_unit
            and r.quality_grade >= current_resource.quality_grade
        ]

        if not alternatives:
            return None

        # Find cheapest alternative that meets requirements
        cheapest_alternative = min(alternatives, key=lambda x: x.cost_per_unit)

        # Create alternative allocation
        alternative_allocation = ResourceAllocation(
            project_id=allocation.project_id,
            resource_id=cheapest_alternative.id,
            resource_name=cheapest_alternative.name,
            quantity=allocation.quantity,
            allocation_date=datetime.now().isoformat(),
            duration_hours=allocation.duration_hours,
            start_time=allocation.start_time,
            priority=allocation.priority,
            cost=cheapest_alternative.cost_per_unit
            * allocation.quantity
            * allocation.duration_hours,
            status="proposed_alternative",
            constraints=allocation.constraints,
            metadata={
                "original_resource": allocation.resource_name,
                "cost_savings": allocation.cost
                - (
                    cheapest_alternative.cost_per_unit
                    * allocation.quantity
                    * allocation.duration_hours
                ),
                "quality_comparison": (
                    f"{cheapest_alternative.quality_grade} vs "
                    f"{current_resource.quality_grade}"
                ),
            },
        )

        return alternative_allocation

    async def _calculate_allocation_metrics(
        self, allocations: List[ResourceAllocation]
    ) -> Dict[str, Any]:
        """Calculate metrics for allocations."""
        if not allocations:
            return {}

        total_cost = sum(a.cost for a in allocations)
        total_quantity = sum(a.quantity for a in allocations)
        avg_duration = sum(a.duration_hours for a in allocations) / len(allocations)

        # Calculate resource type distribution
        type_distribution = {}
        for alloc in allocations:
            resource = self.resource_inventory.get(alloc.resource_id)
            if resource:
                resource_type = resource.type.value
                type_distribution[resource_type] = (
                    type_distribution.get(resource_type, 0) + alloc.quantity
                )

        # Calculate utilization rates
        utilization_rates = {}
        for alloc in allocations:
            resource = self.resource_inventory.get(alloc.resource_id)
            if resource:
                utilization = (
                    alloc.quantity / resource.quantity if resource.quantity > 0 else 1.0
                )
                utilization_rates[alloc.resource_id] = utilization

        avg_utilization = (
            sum(utilization_rates.values()) / len(utilization_rates)
            if utilization_rates
            else 0
        )

        return {
            "total_cost": total_cost,
            "total_quantity": total_quantity,
            "average_duration_hours": avg_duration,
            "resource_type_distribution": type_distribution,
            "average_utilization_rate": avg_utilization,
            "allocations_count": len(allocations),
            "unique_resources": len(set(a.resource_id for a in allocations)),
        }

    async def _optimize_allocation(self, **kwargs) -> Dict[str, Any]:
        """
        Optimize existing resource allocations.

        Args:
            project_id: Project identifier
            optimization_criteria: Criteria for optimization
            constraints: Optimization constraints

        Returns:
            Optimization results
        """
        project_id = kwargs.get("project_id")
        optimization_criteria = kwargs.get("optimization_criteria", ["cost", "time"])
        constraints = kwargs.get("constraints", {})

        if not project_id:
            return {"success": False, "error": "No project ID provided"}

        # Get current allocations
        current_allocations = self.allocation_history.get(project_id, [])

        if not current_allocations:
            return {
                "success": False,
                "error": f"No allocations found for project {project_id}",
                "project_id": project_id,
            }

        logger.info(f"Optimizing allocations for project {project_id}")

        # Perform optimization
        optimization_results = []
        total_savings = 0

        for allocation in current_allocations:
            if allocation.status == "allocated":
                # Try to optimize this allocation
                optimized = await self._optimize_single_allocation(
                    allocation, optimization_criteria, constraints
                )

                if optimized and optimized.cost < allocation.cost:
                    savings = allocation.cost - optimized.cost
                    total_savings += savings

                    optimization_results.append(
                        {
                            "original": (
                                allocation.dict()
                                if hasattr(allocation, "dict")
                                else allocation
                            ),
                            "optimized": (
                                optimized.dict()
                                if hasattr(optimized, "dict")
                                else optimized
                            ),
                            "savings": savings,
                            "savings_percentage": (
                                (savings / allocation.cost * 100)
                                if allocation.cost > 0
                                else 0
                            ),
                        }
                    )

        # Calculate overall optimization metrics
        total_original_cost = sum(
            a.cost for a in current_allocations if a.status == "allocated"
        )
        optimization_rate = len(optimization_results) / len(
            [a for a in current_allocations if a.status == "allocated"]
        )

        return {
            "success": True,
            "data": {
                "project_id": project_id,
                "optimization_results": optimization_results,
                "optimization_metrics": {
                    "total_savings": total_savings,
                    "total_original_cost": total_original_cost,
                    "savings_percentage": (
                        (total_savings / total_original_cost * 100)
                        if total_original_cost > 0
                        else 0
                    ),
                    "optimized_allocations": len(optimization_results),
                    "total_allocations": len(
                        [a for a in current_allocations if a.status == "allocated"]
                    ),
                    "optimization_rate": optimization_rate,
                },
                "optimization_criteria": optimization_criteria,
                "constraints_applied": constraints,
            },
            "metadata": {
                "optimized_at": datetime.now().isoformat(),
                "optimizer": self.config.name,
            },
        }

    async def _optimize_single_allocation(
        self,
        allocation: ResourceAllocation,
        criteria: List[str],
        constraints: Dict[str, Any],
    ) -> Optional[ResourceAllocation]:
        """Optimize a single resource allocation."""
        resource = self.resource_inventory.get(allocation.resource_id)

        if not resource:
            return None

        # Apply different optimization strategies based on criteria
        optimized_allocation = None

        if "cost" in criteria:
            # Try cost optimization
            cost_optimized = await self._optimize_for_cost(allocation, constraints)
            if cost_optimized and (
                not optimized_allocation
                or cost_optimized.cost < optimized_allocation.cost
            ):
                optimized_allocation = cost_optimized

        if "time" in criteria and (not optimized_allocation or "cost" not in criteria):
            # Try time optimization
            time_optimized = await self._optimize_for_time(allocation, constraints)
            if time_optimized and (
                not optimized_allocation
                or time_optimized.duration_hours < optimized_allocation.duration_hours
            ):
                optimized_allocation = time_optimized

        if "quality" in criteria and (
            not optimized_allocation
            or "cost" not in criteria
            and "time" not in criteria
        ):
            # Try quality optimization
            quality_optimized = await self._optimize_for_quality(
                allocation, constraints
            )
            if quality_optimized:
                optimized_allocation = quality_optimized

        return optimized_allocation

    async def _optimize_for_cost(
        self, allocation: ResourceAllocation, constraints: Dict[str, Any]
    ) -> Optional[ResourceAllocation]:
        """Optimize allocation for cost reduction."""
        return await self._find_cheaper_alternative(allocation)

    async def _optimize_for_time(
        self, allocation: ResourceAllocation, constraints: Dict[str, Any]
    ) -> Optional[ResourceAllocation]:
        """Optimize allocation for time reduction."""
        resource = self.resource_inventory.get(allocation.resource_id)

        if not resource:
            return None

        # Look for resources with shorter lead times
        alternatives = [
            r
            for r in self.resource_inventory.values()
            if r.type == resource.type
            and r.id != resource.id
            and r.lead_time_days < resource.lead_time_days
            and r.quality_grade >= resource.quality_grade
        ]

        if not alternatives:
            return None

        # Find alternative with shortest lead time
        fastest_alternative = min(alternatives, key=lambda x: x.lead_time_days)

        # Create optimized allocation
        optimized = ResourceAllocation(
            project_id=allocation.project_id,
            resource_id=fastest_alternative.id,
            resource_name=fastest_alternative.name,
            quantity=allocation.quantity,
            allocation_date=datetime.now().isoformat(),
            duration_hours=allocation.duration_hours,
            start_time=allocation.start_time,
            priority=allocation.priority,
            cost=fastest_alternative.cost_per_unit
            * allocation.quantity
            * allocation.duration_hours,
            status="time_optimized",
            constraints=allocation.constraints,
            metadata={
                "original_resource": allocation.resource_name,
                "time_savings_days": resource.lead_time_days
                - fastest_alternative.lead_time_days,
                "cost_impact": (
                    fastest_alternative.cost_per_unit - resource.cost_per_unit
                )
                * allocation.quantity
                * allocation.duration_hours,
            },
        )

        return optimized

    async def _optimize_for_quality(
        self, allocation: ResourceAllocation, constraints: Dict[str, Any]
    ) -> Optional[ResourceAllocation]:
        """Optimize allocation for quality improvement."""
        resource = self.resource_inventory.get(allocation.resource_id)

        if not resource:
            return None

        # Look for higher quality resources
        quality_ranking = {
            "standard": 1,
            "certified": 2,
            "precision": 3,
            "aerospace": 4,
        }
        current_quality_rank = quality_ranking.get(resource.quality_grade, 0)

        alternatives = [
            r
            for r in self.resource_inventory.values()
            if r.type == resource.type
            and r.id != resource.id
            and quality_ranking.get(r.quality_grade, 0) > current_quality_rank
        ]

        if not alternatives:
            return None

        # Find alternative with highest quality
        highest_quality_alternative = max(
            alternatives, key=lambda x: quality_ranking.get(x.quality_grade, 0)
        )

        # Create optimized allocation
        quality_improvement = (
            f"{resource.quality_grade} -> {highest_quality_alternative.quality_grade}"
        )
        cost_impact_val = (
            (highest_quality_alternative.cost_per_unit - resource.cost_per_unit)
            * allocation.quantity
            * allocation.duration_hours
        )

        optimized = ResourceAllocation(
            project_id=allocation.project_id,
            resource_id=highest_quality_alternative.id,
            resource_name=highest_quality_alternative.name,
            quantity=allocation.quantity,
            allocation_date=datetime.now().isoformat(),
            duration_hours=allocation.duration_hours,
            start_time=allocation.start_time,
            priority=allocation.priority,
            cost=(
                highest_quality_alternative.cost_per_unit
                * allocation.quantity
                * allocation.duration_hours
            ),
            status="quality_optimized",
            constraints=allocation.constraints,
            metadata={
                "original_resource": allocation.resource_name,
                "quality_improvement": quality_improvement,
                "cost_impact": cost_impact_val,
            },
        )

        return optimized

    async def _check_constraints(self, **kwargs) -> Dict[str, Any]:
        """Check constraints for resources or allocations."""
        resources = kwargs.get("resources", [])
        allocations = kwargs.get("allocations", [])
        constraint_types = kwargs.get("constraint_types", [])

        if not resources and not allocations:
            return {"success": False, "error": "No resources or allocations provided"}

        constraint_checks = []

        # Check resource constraints
        for resource in resources:
            if isinstance(resource, dict):
                resource_id = resource.get("id")
                resource_obj = self.resource_inventory.get(resource_id)
                if resource_obj:
                    checks = await self._check_resource_constraints(
                        resource_obj, constraint_types
                    )
                    constraint_checks.extend(checks)

        # Check allocation constraints
        for allocation in allocations:
            if isinstance(allocation, dict):
                resource_id = allocation.get("resource_id")
                resource_obj = self.resource_inventory.get(resource_id)
                if resource_obj:
                    checks = await self._check_allocation_constraints(
                        allocation, resource_obj, constraint_types
                    )
                    constraint_checks.extend(checks)

        # Determine overall constraint compliance
        all_satisfied = all(
            check.get("satisfied", False) for check in constraint_checks
        )

        return {
            "success": True,
            "data": {
                "constraint_checks": constraint_checks,
                "all_constraints_satisfied": all_satisfied,
                "total_checks": len(constraint_checks),
                "satisfied_checks": sum(
                    1 for c in constraint_checks if c.get("satisfied", False)
                ),
                "violated_checks": sum(
                    1 for c in constraint_checks if not c.get("satisfied", False)
                ),
            },
        }

    async def _check_resource_constraints(
        self, resource: Resource, constraint_types: List[str]
    ) -> List[Dict[str, Any]]:
        """Check constraints for a single resource."""
        checks = []

        for constraint in resource.constraints:
            if not constraint_types or constraint.type.value in constraint_types:
                # Evaluate constraint
                satisfied = await self._evaluate_resource_constraint(
                    resource, constraint
                )

                checks.append(
                    {
                        "resource_id": resource.id,
                        "resource_name": resource.name,
                        "constraint_type": constraint.type.value,
                        "constraint_value": constraint.value,
                        "constraint_unit": constraint.unit,
                        "constraint_description": constraint.description,
                        "satisfied": satisfied,
                        "actual_value": await self._get_actual_value(
                            resource, constraint
                        ),
                        "violation": (
                            None
                            if satisfied
                            else {
                                "limit": constraint.value,
                                "actual": await self._get_actual_value(
                                    resource, constraint
                                ),
                            }
                        ),
                    }
                )

        return checks

    async def _check_allocation_constraints(
        self,
        allocation: Dict[str, Any],
        resource: Resource,
        constraint_types: List[str],
    ) -> List[Dict[str, Any]]:
        """Check constraints for an allocation."""
        checks = []

        # Check resource constraints
        resource_checks = await self._check_resource_constraints(
            resource, constraint_types
        )
        checks.extend(resource_checks)

        # Check allocation-specific constraints
        allocation_constraints = allocation.get("constraints", [])
        for constraint in allocation_constraints:
            if not constraint_types or constraint.get("type") in constraint_types:
                satisfied = await self._evaluate_allocation_constraint(
                    allocation, constraint
                )

                checks.append(
                    {
                        "allocation_id": allocation.get("id"),
                        "resource_id": resource.id,
                        "constraint_type": constraint.get("type"),
                        "constraint_value": constraint.get("value"),
                        "constraint_unit": constraint.get("unit"),
                        "constraint_description": constraint.get("description"),
                        "satisfied": satisfied,
                        "violation": (
                            None
                            if satisfied
                            else {
                                "limit": constraint.get("value"),
                                "actual": await self._get_allocation_actual_value(
                                    allocation, constraint
                                ),
                            }
                        ),
                    }
                )

        return checks

    async def _evaluate_resource_constraint(
        self, resource: Resource, constraint: Constraint
    ) -> bool:
        """Evaluate a constraint for a resource."""
        if constraint.type == ConstraintType.CAPACITY:
            # Check if resource usage is within capacity
            current_allocations = await self._get_current_allocations(resource.id)
            allocated_quantity = sum(alloc.quantity for alloc in current_allocations)
            return allocated_quantity <= constraint.value

        elif constraint.type == ConstraintType.QUALITY:
            # Check quality meets minimum standard
            return resource.quality_grade in ["precision", "aerospace"]  # Simplified

        else:
            # Default: assume satisfied
            return True

    async def _evaluate_allocation_constraint(
        self, allocation: Dict[str, Any], constraint: Dict[str, Any]
    ) -> bool:
        """Evaluate a constraint for an allocation."""
        constraint_type = constraint.get("type")
        constraint_value = constraint.get("value")

        if constraint_type == "budget":
            allocation_cost = allocation.get("cost", 0)
            return allocation_cost <= constraint_value

        elif constraint_type == "time":
            allocation_duration = allocation.get("duration_hours", 0)
            return allocation_duration <= constraint_value

        else:
            return True

    async def _get_actual_value(
        self, resource: Resource, constraint: Constraint
    ) -> Any:
        """Get actual value for constraint evaluation."""
        if constraint.type == ConstraintType.CAPACITY:
            current_allocations = await self._get_current_allocations(resource.id)
            return sum(alloc.quantity for alloc in current_allocations)

        elif constraint.type == ConstraintType.QUALITY:
            return resource.quality_grade

        else:
            return None

    async def _get_allocation_actual_value(
        self, allocation: Dict[str, Any], constraint: Dict[str, Any]
    ) -> Any:
        """Get actual value for allocation constraint evaluation."""
        constraint_type = constraint.get("type")

        if constraint_type == "budget":
            return allocation.get("cost", 0)

        elif constraint_type == "time":
            return allocation.get("duration_hours", 0)

        else:
            return None

    async def _evaluate_constraint(
        self,
        constraint: Constraint,
        resource: Resource,
        requirement: ResourceRequirement,
    ) -> Dict[str, Any]:
        """Evaluate a single constraint."""
        # Simplified constraint evaluation
        passed = True
        violation = None

        if constraint.type == ConstraintType.CAPACITY:
            total_required = requirement.quantity * requirement.duration_hours
            if total_required > constraint.value:
                passed = False
                violation = {
                    "type": "capacity_exceeded",
                    "limit": constraint.value,
                    "required": total_required,
                }

        return {"passed": passed, "violation": violation}

    async def _validate_against_tests(self, **kwargs) -> Dict[str, Any]:
        """Validate resources against test run history."""
        resources = kwargs.get("resources", [])
        test_criteria = kwargs.get("test_criteria", {})

        if not resources:
            return {"success": False, "error": "No resources provided"}

        validation_results = []

        for resource in resources:
            if isinstance(resource, dict):
                resource_id = resource.get("id")
            else:
                resource_id = resource

            # Get test history for resource
            test_history = self.test_history.get(resource_id, [])

            # Validate against test criteria
            validation_result = await self._validate_resource_against_tests(
                resource_id, test_history, test_criteria
            )
            validation_results.append(validation_result)

        # Calculate overall validation
        all_valid = all(r.get("valid", False) for r in validation_results)
        avg_test_success_rate = (
            sum(r.get("test_success_rate", 0) for r in validation_results)
            / len(validation_results)
            if validation_results
            else 0
        )

        return {
            "success": True,
            "data": {
                "validation_results": validation_results,
                "all_valid": all_valid,
                "average_test_success_rate": avg_test_success_rate,
                "resources_validated": len(resources),
                "valid_resources": sum(
                    1 for r in validation_results if r.get("valid", False)
                ),
            },
        }

    async def _validate_resource_against_tests(
        self,
        resource_id: str,
        test_history: List[TestResult],
        test_criteria: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Validate a single resource against test history."""
        if not test_history:
            return {
                "resource_id": resource_id,
                "valid": False,
                "test_count": 0,
                "test_success_rate": 0,
                "message": "No test history available",
                "recommendation": "Run validation tests before use",
            }

        # Filter recent tests
        recent_days = test_criteria.get("recent_days", 90)
        cutoff_date = datetime.now() - timedelta(days=recent_days)
        recent_tests = [
            t for t in test_history if datetime.fromisoformat(t.timestamp) > cutoff_date
        ]

        if not recent_tests:
            return {
                "resource_id": resource_id,
                "valid": False,
                "test_count": len(test_history),
                "recent_test_count": 0,
                "test_success_rate": 0,
                "message": f"No recent tests (last {recent_days} days)",
                "recommendation": "Run updated validation tests",
            }

        # Calculate success rate
        successful_tests = [t for t in recent_tests if t.success]
        success_rate = len(successful_tests) / len(recent_tests)

        # Check against minimum success rate
        min_success_rate = test_criteria.get("min_success_rate", 0.95)
        passed = success_rate >= min_success_rate

        # Get test details
        test_details = []
        for test in recent_tests[:3]:  # Include up to 3 most recent tests
            test_details.append(
                {
                    "timestamp": test.timestamp,
                    "success": test.success,
                    "test_type": test.test_type,
                    "parameters": test.parameters,
                }
            )

        return {
            "resource_id": resource_id,
            "valid": passed,
            "test_count": len(test_history),
            "recent_test_count": len(recent_tests),
            "test_success_rate": success_rate,
            "min_success_rate": min_success_rate,
            "recent_tests": test_details,
            "recommendation": (
                f"Improve resource quality, current success rate: {success_rate:.1%}"
                if not passed
                else "Resource meets test criteria"
            ),
        }

    async def _monitor_utilization(self, **kwargs) -> Dict[str, Any]:
        """Monitor resource utilization."""
        resource_ids = kwargs.get("resource_ids", [])
        time_period_days = kwargs.get("time_period_days", 30)

        if not resource_ids:
            # Monitor all resources
            resource_ids = list(self.resource_inventory.keys())

        utilization_data = []

        for resource_id in resource_ids:
            resource = self.resource_inventory.get(resource_id)
            if resource:
                utilization = await self._calculate_resource_utilization(
                    resource, time_period_days
                )
                utilization_data.append(utilization)

        # Calculate overall utilization metrics
        if utilization_data:
            avg_utilization = sum(
                u.get("utilization_rate", 0) for u in utilization_data
            ) / len(utilization_data)
            underutilized = [
                u for u in utilization_data if u.get("utilization_rate", 0) < 0.5
            ]
            overutilized = [
                u for u in utilization_data if u.get("utilization_rate", 0) > 0.9
            ]
        else:
            avg_utilization = 0
            underutilized = []
            overutilized = []

        return {
            "success": True,
            "data": {
                "utilization_data": utilization_data,
                "overall_metrics": {
                    "average_utilization_rate": avg_utilization,
                    "underutilized_resources": len(underutilized),
                    "overutilized_resources": len(overutilized),
                    "optimal_range": "50%-90%",
                    "monitoring_period_days": time_period_days,
                },
                "recommendations": await self._generate_utilization_recommendations(
                    underutilized, overutilized
                ),
            },
        }

    async def _calculate_resource_utilization(
        self, resource: Resource, time_period_days: int
    ) -> Dict[str, Any]:
        """Calculate utilization for a single resource."""
        # Get allocations in time period
        cutoff_date = datetime.now() - timedelta(days=time_period_days)
        relevant_allocations = []

        for project_allocations in self.allocation_history.values():
            for allocation in project_allocations:
                if allocation.resource_id == resource.id:
                    allocation_date = datetime.fromisoformat(allocation.allocation_date)
                    if allocation_date > cutoff_date:
                        relevant_allocations.append(allocation)

        # Calculate utilization
        total_allocated = sum(alloc.quantity for alloc in relevant_allocations)
        utilization_rate = (
            total_allocated / resource.quantity if resource.quantity > 0 else 0
        )

        # Determine utilization status
        if utilization_rate < 0.5:
            status = "underutilized"
        elif utilization_rate > 0.9:
            status = "overutilized"
        else:
            status = "optimal"

        return {
            "resource_id": resource.id,
            "resource_name": resource.name,
            "resource_type": resource.type.value,
            "total_capacity": resource.quantity,
            "allocated_quantity": total_allocated,
            "utilization_rate": utilization_rate,
            "status": status,
            "allocations_count": len(relevant_allocations),
            "time_period_days": time_period_days,
        }

    async def _generate_utilization_recommendations(
        self, underutilized: List[Dict[str, Any]], overutilized: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate recommendations based on utilization analysis."""
        recommendations = []

        for resource in underutilized:
            recommendations.append(
                {
                    "resource_id": resource["resource_id"],
                    "resource_name": resource["resource_name"],
                    "issue": "Underutilized",
                    "utilization_rate": resource["utilization_rate"],
                    "recommendation": "Consider reallocating or reducing inventory",
                    "priority": "low",
                }
            )

        for resource in overutilized:
            recommendations.append(
                {
                    "resource_id": resource["resource_id"],
                    "resource_name": resource["resource_name"],
                    "issue": "Overutilized",
                    "utilization_rate": resource["utilization_rate"],
                    "recommendation": "Increase capacity or find alternative resources",
                    "priority": "high",
                }
            )

        return recommendations

    async def _get_current_allocations(
        self, resource_id: str
    ) -> List[ResourceAllocation]:
        """Get current allocations for a resource."""
        current_allocations = []

        for project_allocations in self.allocation_history.values():
            for allocation in project_allocations:
                if (
                    allocation.resource_id == resource_id
                    and allocation.status == "allocated"
                ):
                    current_allocations.append(allocation)

        return current_allocations

    async def _dict_to_requirement(self, data: Dict[str, Any]) -> ResourceRequirement:
        """Convert dictionary to ResourceRequirement."""
        return ResourceRequirement(
            resource_type=ResourceType(data.get("resource_type", "material")),
            resource_id=data.get("resource_id", ""),
            quantity=data.get("quantity", 0.0),
            duration_hours=data.get("duration_hours", 1.0),
            start_time=data.get("start_time"),
            priority=data.get("priority", "medium"),
            constraints=data.get("constraints", []),
        )

    async def _handle_custom_resource_task(self, task: str, **kwargs) -> Dict[str, Any]:
        """Handle custom resource management tasks."""
        # Use Semantic Kernel for custom tasks
        try:
            # Create a function for this specific task
            @kernel_function(
                name=task, description=f"Custom resource management task: {task}"
            )
            async def custom_resource_function(input: str) -> str:
                return f"Executed custom resource task: {task} with input: {input}"

            # Add to kernel and execute
            self.kernel.add_function(
                plugin_name="resource_custom_tasks", function=custom_resource_function
            )

            result = await custom_resource_function(kwargs.get("input", ""))

            return {"success": True, "task": task, "result": result}

        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to execute custom resource task: {str(e)}",
            }

    async def get_resource_statistics(self) -> Dict[str, Any]:
        """Get resource management statistics."""
        total_resources = len(self.resource_inventory)
        total_allocations = sum(
            len(allocations) for allocations in self.allocation_history.values()
        )

        # Calculate total value
        total_inventory_value = 0
        for resource in self.resource_inventory.values():
            total_inventory_value += resource.quantity * resource.cost_per_unit

        # Calculate resource type distribution
        type_distribution = {}
        for resource in self.resource_inventory.values():
            resource_type = resource.type.value
            type_distribution[resource_type] = (
                type_distribution.get(resource_type, 0) + 1
            )

        return {
            "total_resources": total_resources,
            "total_allocations": total_allocations,
            "total_inventory_value": total_inventory_value,
            "resource_type_distribution": type_distribution,
            "projects_with_allocations": len(self.allocation_history),
            "test_history_entries": sum(
                len(tests) for tests in self.test_history.values()
            ),
        }
