"""
Base schemas and common data structures for the supply chain system.
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from uuid import UUID, uuid4

from pydantic import BaseModel as PydanticBaseModel
from pydantic import ConfigDict, EmailStr, Field, field_validator, model_validator


class BaseModel(PydanticBaseModel):
    """Base model with common fields and configuration."""

    model_config = ConfigDict(arbitrary_types_allowed=True)


class StatusEnum(str, Enum):
    """Status enumeration for workflow states."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PriorityEnum(str, Enum):
    """Priority levels for supply chain tasks."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TimestampMixin(BaseModel):
    """Mixin for timestamp fields."""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("updated_at", mode="before")
    @classmethod
    def set_updated_at_now(cls, v):
        """Ensure updated_at is set to current UTC time on validation."""
        return datetime.now(UTC)


class AuditMixin(TimestampMixin):
    """Mixin for audit trail fields."""

    created_by: str = Field(default="system")
    updated_by: str = Field(default="system")
    version: int = Field(default=1)


class MaterialCategory(str, Enum):
    """Categories for materials in aerospace industry."""

    RAW_MATERIAL = "raw_material"
    COMPONENT = "component"
    SUB_ASSEMBLY = "sub_assembly"
    FINISHED_GOOD = "finished_good"
    CONSUMABLE = "consumable"
    TOOLING = "tooling"


class QualityGrade(str, Enum):
    """Quality grades for aerospace components."""

    AEROSPACE = "aerospace_grade"
    INDUSTRIAL = "industrial_grade"
    COMMERCIAL = "commercial_grade"
    MIL_SPEC = "mil_spec"
    CUSTOM = "custom_grade"


class AgentType(str, Enum):
    """Types of agents in the system."""

    ORCHESTRATOR = "orchestrator"
    BOM_GENERATOR = "bom_generator"
    INVENTORY_CHECKER = "inventory_checker"
    SUPPLIER_ANALYZER = "supplier_analyzer"
    PO_CREATOR = "po_creator"
    VALIDATOR = "validator"
    RESOURCE_MANAGER = "resource_manager"


class WorkflowStatus(str, Enum):
    """Status of workflow execution."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PriorityLevel(str, Enum):
    """Priority levels for tasks."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class AgentResponse(BaseModel):
    """Standard response model for agent operations."""

    model_config = ConfigDict(from_attributes=True)

    success: bool = Field(..., description="Whether the operation was successful")
    message: str = Field(..., description="Response message")
    data: Optional[Dict[str, Any]] = Field(default=None, description="Response data")
    agent_type: AgentType = Field(
        ..., description="Type of agent that generated the response"
    )
    execution_time: float = Field(..., description="Execution time in seconds")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Response timestamp"
    )
    request_id: UUID = Field(
        default_factory=uuid4, description="Unique request identifier"
    )
    error_details: Optional[str] = Field(
        default=None, description="Error details if any"
    )

    @field_validator("data")
    @classmethod
    def validate_data(cls, v: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Validate that data is JSON serializable."""
        if v is not None:
            # Simple validation by checking if it can be converted to string
            import json

            try:
                json.dumps(v)
            except (TypeError, ValueError) as e:
                raise ValueError(f"Data must be JSON serializable: {e}")
        return v


class AgentContext(BaseModel):
    """Context object passed between agents in workflows."""

    model_config = ConfigDict(from_attributes=True)

    # Workflow Context
    workflow_id: UUID = Field(
        default_factory=uuid4, description="Unique workflow identifier"
    )
    parent_workflow_id: Optional[UUID] = Field(
        default=None, description="Parent workflow if nested"
    )
    current_step: int = Field(default=0, description="Current step in workflow")
    total_steps: int = Field(default=1, description="Total steps in workflow")

    # Execution Context
    status: WorkflowStatus = Field(
        default=WorkflowStatus.PENDING, description="Current workflow status"
    )
    priority: PriorityLevel = Field(
        default=PriorityLevel.MEDIUM, description="Workflow priority"
    )
    retry_count: int = Field(default=0, description="Number of retry attempts")
    max_retries: int = Field(default=3, description="Maximum retry attempts")

    # Data Context
    input_data: Dict[str, Any] = Field(
        default_factory=dict, description="Input data for the workflow"
    )
    intermediate_results: Dict[str, Any] = Field(
        default_factory=dict, description="Results from previous steps"
    )
    final_result: Optional[Dict[str, Any]] = Field(
        default=None, description="Final workflow result"
    )

    # Agent Context
    current_agent: Optional[AgentType] = Field(
        default=None, description="Current agent executing"
    )
    agent_history: List[Dict[str, Any]] = Field(
        default_factory=list, description="History of agent executions"
    )

    # Metadata
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Context creation time"
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Last update time"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    @field_validator("intermediate_results", "input_data", "metadata")
    @classmethod
    def validate_dicts(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        """Validate that dictionary values are serializable."""
        import json

        try:
            json.dumps(v)
        except (TypeError, ValueError):
            # Convert non-serializable objects to strings
            return {
                k: (
                    str(v)
                    if not isinstance(v, (str, int, float, bool, type(None)))
                    else v
                )
                for k, v in v.items()
            }
        return v

    def add_intermediate_result(self, key: str, value: Any) -> None:
        """Add an intermediate result to the context."""
        self.intermediate_results[key] = value
        self.updated_at = datetime.now(UTC)

    def add_agent_history(self, agent_type: AgentType, result: AgentResponse) -> None:
        """Add agent execution to history."""
        self.agent_history.append(
            {
                "agent_type": agent_type,
                "timestamp": datetime.now(UTC),
                "success": result.success,
                "execution_time": result.execution_time,
                "message": result.message,
            }
        )
        self.updated_at = datetime.now(UTC)

    def update_step(self, step: int) -> None:
        """Update the current step."""
        self.current_step = step
        self.updated_at = datetime.now(UTC)

    def increment_retry(self) -> None:
        """Increment retry count."""
        self.retry_count += 1
        self.updated_at = datetime.now(UTC)

    def should_retry(self) -> bool:
        """Check if workflow should retry."""
        return self.retry_count < self.max_retries

    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary."""
        return self.model_dump()

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentContext":
        """Create context from dictionary."""
        return cls(**data)


class WorkflowRequest(BaseModel):
    """Request model for initiating a workflow."""

    product_name: str = Field(..., description="Name of the product")
    quantity: int = Field(1, ge=1, description="Quantity required")
    priority: PriorityLevel = Field(
        default=PriorityLevel.MEDIUM, description="Request priority"
    )
    due_date: Optional[datetime] = Field(default=None, description="Required by date")
    custom_parameters: Dict[str, Any] = Field(
        default_factory=dict, description="Additional parameters"
    )
    validate_resources: bool = Field(
        default=True, description="Whether to validate against resources/test runs"
    )


class ComponentSpec(BaseModel):
    """Specification for a single component."""

    part_number: str = Field(..., description="Unique part number")
    description: str = Field(..., description="Component description")
    quantity_per_unit: float = Field(
        ..., gt=0, description="Quantity needed per product unit"
    )
    unit_of_measure: str = Field("pcs", description="Unit of measurement")
    material_spec: Optional[str] = Field(
        default=None, description="Material specification"
    )
    tolerance: Optional[str] = Field(default=None, description="Engineering tolerance")
    certification_required: bool = Field(
        default=True, description="Whether certification is required"
    )

    @field_validator("part_number")
    @classmethod
    def validate_part_number(cls, v: str) -> str:
        """Validate part number format."""
        if not v.strip():
            raise ValueError("Part number cannot be empty")
        return v.upper().strip()


class BOM(BaseModel):
    """Bill of Materials model."""

    bom_id: UUID = Field(default_factory=uuid4, description="Unique BOM identifier")
    product_name: str = Field(..., description="Product name")
    version: str = Field("1.0", description="BOM version")
    components: List[ComponentSpec] = Field(
        ..., min_length=1, description="List of components"
    )
    total_components: int = Field(..., description="Total number of unique components")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Creation time"
    )
    revision_history: List[Dict[str, Any]] = Field(
        default_factory=list, description="Revision history"
    )

    @field_validator("total_components")
    @classmethod
    def validate_total_components(cls, v: int, info) -> int:
        """Validate total components matches component list length."""
        if "components" in info.data:
            actual_components = len(info.data["components"])
            if v != actual_components:
                msg = (
                    f"total_components ({v}) must match "
                    f"actual components ({actual_components})"
                )
                raise ValueError(msg)
        return v


class InventoryItem(BaseModel):
    """Inventory item model."""

    part_number: str = Field(..., description="Part number")
    current_stock: int = Field(..., ge=0, description="Current stock level")
    min_stock_level: int = Field(..., ge=0, description="Minimum stock level")
    max_stock_level: int = Field(..., ge=0, description="Maximum stock level")
    location: str = Field(..., description="Warehouse location")
    lead_time_days: int = Field(..., ge=0, description="Lead time in days")
    unit_cost: float = Field(..., ge=0, description="Cost per unit")
    last_updated: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Last update time"
    )

    def is_available(self, required_quantity: int) -> bool:
        """Check if required quantity is available."""
        return self.current_stock >= required_quantity

    def needs_reorder(self) -> bool:
        """Check if item needs reorder."""
        return self.current_stock <= self.min_stock_level


class Supplier(BaseModel):
    """Supplier model."""

    supplier_id: str = Field(..., description="Unique supplier identifier")
    name: str = Field(..., description="Supplier name")
    score: float = Field(..., ge=0, le=100, description="Quality score (0-100)")
    lead_time_days: int = Field(..., ge=0, description="Average lead time in days")
    reliability: float = Field(..., ge=0, le=1, description="Reliability score (0-1)")
    compliance_certified: bool = Field(
        default=True, description="Whether supplier is compliance certified"
    )
    active_contract: bool = Field(
        default=True, description="Whether active contract exists"
    )
    pricing_tier: str = Field(..., description="Pricing tier (A, B, C)")
    contact_info: Dict[str, str] = Field(
        default_factory=dict, description="Contact information"
    )

    @field_validator("pricing_tier")
    @classmethod
    def validate_pricing_tier(cls, v: str) -> str:
        """Validate pricing tier is A, B, or C."""
        if v.upper() not in ["A", "B", "C"]:
            raise ValueError("pricing_tier must be A, B, or C")
        return v.upper()


class PurchaseOrder(BaseModel):
    """Purchase Order model."""

    po_number: str = Field(..., description="Purchase order number")
    supplier_id: str = Field(..., description="Supplier identifier")
    items: List[Dict[str, Union[str, int, float]]] = Field(
        ..., min_length=1, description="Order items"
    )
    total_amount: float = Field(..., ge=0, description="Total order amount")
    currency: str = Field(default="USD", description="Currency")
    delivery_date: datetime = Field(..., description="Expected delivery date")
    terms_and_conditions: str = Field(
        default="Standard terms apply", description="Terms and conditions"
    )
    status: str = Field(default="pending", description="PO status")
    created_by: str = Field(default="system", description="Created by")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Creation time"
    )

    @field_validator("po_number")
    @classmethod
    def validate_po_number(cls, v: str) -> str:
        """Validate PO number format."""
        if not v.startswith("PO-"):
            raise ValueError("PO number must start with 'PO-'")
        return v


class WorkflowStage(str, Enum):
    """Stages of workflow execution."""

    INITIATION = "initiation"
    BOM_GENERATION = "bom_generation"
    INVENTORY_CHECK = "inventory_check"
    SUPPLIER_ANALYSIS = "supplier_analysis"
    PO_CREATION = "po_creation"
    VALIDATION = "validation"
    RESOURCE_VALIDATION = "resource_validation"
    COMPLETION = "completion"


class AgentStatus(str, Enum):
    """Status of individual agents."""

    IDLE = "idle"
    BUSY = "busy"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    WAITING = "waiting"


class TaskAssignment(BaseModel):
    """Model for task assignments between agents."""

    model_config = ConfigDict(from_attributes=True)

    task_id: UUID = Field(default_factory=uuid4, description="Unique task identifier")
    assigned_to: str = Field(..., description="Agent name assigned to task")
    task_type: str = Field(..., description="Type of task")
    description: str = Field(..., description="Task description")
    priority: str = Field(default="medium", description="Task priority")
    status: str = Field(default="pending", description="Task status")
    dependencies: List[UUID] = Field(
        default_factory=list, description="Task dependencies"
    )
    required_capabilities: List[str] = Field(
        default_factory=list, description="Required agent capabilities"
    )
    estimated_duration: float = Field(
        default=30.0, description="Estimated duration in seconds"
    )
    deadline: Optional[datetime] = Field(default=None, description="Task deadline")
    input_data: Dict[str, Any] = Field(
        default_factory=dict, description="Input data for the task"
    )
    output_data: Optional[Dict[str, Any]] = Field(
        default=None, description="Output data from the task"
    )
    error_message: Optional[str] = Field(
        default=None, description="Error message if task failed"
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Task creation time"
    )
    assigned_at: Optional[datetime] = Field(
        default=None, description="When task was assigned"
    )
    started_at: Optional[datetime] = Field(
        default=None, description="When task started execution"
    )
    completed_at: Optional[datetime] = Field(
        default=None, description="When task was completed"
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Last update time"
    )

    def start(self) -> None:
        """Mark task as started."""
        self.started_at = datetime.now(UTC)
        self.status = "in_progress"
        self.updated_at = datetime.now(UTC)

    def complete(self, output_data: Dict[str, Any]) -> None:
        """Mark task as completed with output data."""
        self.completed_at = datetime.now(UTC)
        self.status = "completed"
        self.output_data = output_data
        self.updated_at = datetime.now(UTC)

    def fail(self, error_message: str) -> None:
        """Mark task as failed."""
        self.completed_at = datetime.now(UTC)
        self.status = "failed"
        self.error_message = error_message
        self.updated_at = datetime.now(UTC)

    def is_ready(self) -> bool:
        """Check if task is ready to execute (dependencies met)."""
        return self.status == "pending" and not self.dependencies


class WorkflowResponse(BaseModel):
    """Response model for workflow execution."""

    model_config = ConfigDict(from_attributes=True)

    # Workflow Identification
    workflow_id: UUID = Field(..., description="Unique workflow identifier")
    request_id: Optional[UUID] = Field(
        default=None, description="Original request identifier"
    )

    # Status Information
    success: bool = Field(..., description="Whether workflow completed successfully")
    status: str = Field(..., description="Overall workflow status")
    current_stage: WorkflowStage = Field(..., description="Current stage of workflow")
    progress_percentage: float = Field(
        ..., ge=0, le=100, description="Progress percentage"
    )

    # Results
    stages_completed: List[WorkflowStage] = Field(
        default_factory=list, description="List of completed stages"
    )
    results: Dict[WorkflowStage, Dict[str, Any]] = Field(
        default_factory=dict, description="Results by stage"
    )
    final_output: Optional[Dict[str, Any]] = Field(
        default=None, description="Final workflow output"
    )

    # Performance Metrics
    total_duration: float = Field(..., description="Total workflow duration in seconds")
    stage_durations: Dict[WorkflowStage, float] = Field(
        default_factory=dict, description="Durations by stage"
    )
    agent_performance: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict, description="Agent performance metrics"
    )

    # Task Information
    total_tasks: int = Field(..., description="Total tasks in workflow")
    completed_tasks: int = Field(..., description="Number of completed tasks")
    failed_tasks: int = Field(default=0, description="Number of failed tasks")
    task_assignments: List[TaskAssignment] = Field(
        default_factory=list, description="All task assignments"
    )

    # Quality Metrics
    validation_score: Optional[float] = Field(
        default=None, ge=0, le=100, description="Overall validation score"
    )
    confidence_score: float = Field(
        default=0.0, ge=0, le=1, description="Confidence in results"
    )

    # Error Information
    errors: List[Dict[str, Any]] = Field(
        default_factory=list, description="List of errors encountered"
    )
    warnings: List[Dict[str, Any]] = Field(
        default_factory=list, description="List of warnings generated"
    )

    # Metadata
    created_at: datetime = Field(..., description="Workflow creation time")
    started_at: Optional[datetime] = Field(
        default=None, description="When workflow started"
    )
    completed_at: Optional[datetime] = Field(
        default=None, description="When workflow completed"
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Last update time"
    )

    def add_stage_result(
        self, stage: WorkflowStage, result: Dict[str, Any], duration: float
    ) -> None:
        """Add result from a workflow stage."""
        self.results[stage] = result
        self.stage_durations[stage] = duration
        if stage not in self.stages_completed:
            self.stages_completed.append(stage)

        # Update progress
        total_stages = len(WorkflowStage)
        completed_stages = len(self.stages_completed)
        self.progress_percentage = (completed_stages / total_stages) * 100
        self.current_stage = self._get_next_stage()
        self.updated_at = datetime.now(UTC)

    def add_task_assignment(self, task: TaskAssignment) -> None:
        """Add a task assignment to the workflow."""
        self.task_assignments.append(task)
        self.total_tasks = len(self.task_assignments)
        self.completed_tasks = len(
            [t for t in self.task_assignments if t.status == "completed"]
        )
        self.failed_tasks = len(
            [t for t in self.task_assignments if t.status == "failed"]
        )
        self.updated_at = datetime.now(UTC)

    def add_error(
        self, stage: WorkflowStage, error: str, details: Optional[Dict[str, Any]] = None
    ) -> None:
        """Add an error to the workflow response."""
        error_entry = {
            "stage": stage,
            "error": error,
            "timestamp": datetime.now(UTC),
            "details": details or {},
        }
        self.errors.append(error_entry)
        self.updated_at = datetime.now(UTC)

    def add_warning(
        self,
        stage: WorkflowStage,
        warning: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Add a warning to the workflow response."""
        warning_entry = {
            "stage": stage,
            "warning": warning,
            "timestamp": datetime.now(UTC),
            "details": details or {},
        }
        self.warnings.append(warning_entry)
        self.updated_at = datetime.now(UTC)

    def set_final_output(self, output: Dict[str, Any]) -> None:
        """Set the final workflow output."""
        self.final_output = output
        self.status = "completed"
        self.progress_percentage = 100
        self.completed_at = datetime.now(UTC)
        self.updated_at = datetime.now(UTC)

    def _get_next_stage(self) -> WorkflowStage:
        """Determine the next workflow stage based on completed stages."""
        # Define stage order
        stage_order = [
            WorkflowStage.INITIATION,
            WorkflowStage.BOM_GENERATION,
            WorkflowStage.INVENTORY_CHECK,
            WorkflowStage.SUPPLIER_ANALYSIS,
            WorkflowStage.PO_CREATION,
            WorkflowStage.VALIDATION,
            WorkflowStage.RESOURCE_VALIDATION,
            WorkflowStage.COMPLETION,
        ]

        # Find first uncompleted stage
        for stage in stage_order:
            if stage not in self.stages_completed:
                return stage

        return WorkflowStage.COMPLETION

    def to_summary(self) -> Dict[str, Any]:
        """Create a summary of the workflow response."""
        return {
            "workflow_id": str(self.workflow_id),
            "success": self.success,
            "status": self.status,
            "progress_percentage": self.progress_percentage,
            "current_stage": self.current_stage.value,
            "total_tasks": self.total_tasks,
            "completed_tasks": self.completed_tasks,
            "failed_tasks": self.failed_tasks,
            "total_duration": self.total_duration,
            "validation_score": self.validation_score,
            "confidence_score": self.confidence_score,
            "has_final_output": self.final_output is not None,
        }


class ResourceType(str, Enum):
    """Types of resources available in the system."""

    RAW_MATERIAL = "raw_material"
    COMPONENT = "component"
    MACHINE = "machine"
    LABOR = "labor"
    TEST_EQUIPMENT = "test_equipment"
    SOFTWARE_LICENSE = "software_license"
    TRANSPORT = "transport"
    STORAGE = "storage"


class ResourceStatus(str, Enum):
    """Status of a resource."""

    AVAILABLE = "available"
    IN_USE = "in_use"
    MAINTENANCE = "maintenance"
    RESERVED = "reserved"
    UNAVAILABLE = "unavailable"
    DECOMMISSIONED = "decommissioned"


class TestStatus(str, Enum):
    """Status of a test run."""

    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    PASSED = "passed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    NEEDS_REVIEW = "needs_review"


class ConstraintType(str, Enum):
    """Types of constraints that can be applied."""

    CAPACITY = "capacity"
    TIME = "time"
    COST = "cost"
    QUALITY = "quality"
    COMPLIANCE = "compliance"
    ENVIRONMENTAL = "environmental"
    SAFETY = "safety"


class Resource(BaseModel):
    """Model representing a physical or logical resource in the supply chain."""

    model_config = ConfigDict(from_attributes=True)

    resource_id: str = Field(
        default_factory=lambda: str(uuid4()), description="Unique resource identifier"
    )
    name: str = Field(..., description="Resource name")
    resource_type: ResourceType = Field(..., description="Type of resource")
    description: Optional[str] = Field(default=None, description="Detailed description")

    # Specifications
    specifications: Dict[str, Any] = Field(
        default_factory=dict, description="Technical specifications"
    )
    capabilities: List[str] = Field(
        default_factory=list, description="List of capabilities"
    )
    certifications: List[str] = Field(
        default_factory=list, description="Required certifications"
    )

    # Availability
    status: ResourceStatus = Field(
        default=ResourceStatus.AVAILABLE, description="Current status"
    )
    available_from: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Available from date"
    )
    available_until: Optional[datetime] = Field(
        default=None, description="Available until date"
    )

    # Capacity and Constraints
    capacity: float = Field(
        default=1.0, gt=0, description="Total capacity (units vary by type)"
    )
    current_utilization: float = Field(
        default=0.0, ge=0, le=1, description="Current utilization (0-1)"
    )
    max_utilization: float = Field(
        default=1.0, ge=0, le=1, description="Maximum allowed utilization"
    )

    # Location
    location: str = Field(..., description="Physical or logical location")
    location_code: Optional[str] = Field(
        default=None, description="Location code (e.g., warehouse code)"
    )

    # Compatibility / legacy fields used by ResourceManagerAgent
    lead_time_days: int = Field(default=0, description="Lead time in days")
    quality_grade: str = Field(default="standard", description="Quality grade")


    # Ownership and Cost
    owner: Optional[str] = Field(default=None, description="Resource owner")
    cost_per_hour: Optional[float] = Field(
        default=None, ge=0, description="Cost per hour of usage"
    )
    depreciation_rate: Optional[float] = Field(
        default=None, ge=0, le=1, description="Annual depreciation rate"
    )

    # Maintenance
    last_maintenance: Optional[datetime] = Field(
        default=None, description="Last maintenance date"
    )
    next_maintenance: Optional[datetime] = Field(
        default=None, description="Next scheduled maintenance"
    )
    maintenance_interval_days: int = Field(
        default=365, ge=1, description="Days between maintenance"
    )

    # Metadata
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Last update timestamp"
    )

    @field_validator("capacity", "current_utilization", "max_utilization")
    @classmethod
    def validate_capacity_values(cls, v: float, info) -> float:
        """Validate capacity-related fields."""
        field_name = info.field_name

        if field_name == "current_utilization" and "max_utilization" in info.data:
            max_utilization = info.data["max_utilization"]
            if v > max_utilization:
                raise ValueError(
                    f"current_utilization ({v}) cannot exceed max_utilization ({max_utilization})"
                )

        if field_name == "current_utilization" and "capacity" in info.data:
            capacity = info.data["capacity"]
            if v > capacity:
                raise ValueError(
                    f"current_utilization ({v}) cannot exceed capacity ({capacity})"
                )

        return v

    @field_validator("available_until")
    @classmethod
    def validate_available_dates(
        cls, v: Optional[datetime], info
    ) -> Optional[datetime]:
        """Validate available dates are logical."""
        if v is not None and "available_from" in info.data:
            available_from = info.data["available_from"]
            if v <= available_from:
                raise ValueError("available_until must be after available_from")
        return v

    def get_available_capacity(self) -> float:
        """Get available capacity."""
        return self.capacity * (self.max_utilization - self.current_utilization)

    @model_validator(mode="before")
    @classmethod
    def _map_legacy_resource_inputs(cls, values: dict) -> dict:
        """Map legacy Resource shapes used by ResourceManagerAgent and tests.

        - `id` -> `resource_id`
        - `type` -> `resource_type` (coerce enum or string)
        - `quantity` -> `capacity`
        - `unit` -> `location` (best-effort)
        - `cost_per_unit` -> `cost_per_hour`
        """
        if not isinstance(values, dict):
            return values

        # id -> resource_id
        if "id" in values and "resource_id" not in values:
            values["resource_id"] = values.pop("id")

        # type -> resource_type
        if "type" in values and "resource_type" not in values:
            t = values.pop("type")
            try:
                # If enum with .value, use it
                t_val = t.value if hasattr(t, "value") else str(t)
                values["resource_type"] = ResourceType(t_val)
            except Exception:
                try:
                    values["resource_type"] = ResourceType(str(t))
                except Exception:
                    values["resource_type"] = ResourceType.RAW_MATERIAL

        # quantity -> capacity
        if "quantity" in values and "capacity" not in values:
            try:
                values["capacity"] = float(values.pop("quantity"))
            except Exception:
                values.setdefault("capacity", 1.0)

        # unit -> location (best-effort)
        if "unit" in values and "location" not in values:
            values["location"] = str(values.pop("unit"))

        # cost_per_unit -> cost_per_hour
        if "cost_per_unit" in values and "cost_per_hour" not in values:
            try:
                values["cost_per_hour"] = float(values.pop("cost_per_unit"))
            except Exception:
                pass

        # Ensure required fields have a fallback
        values.setdefault("location", "unknown")
        values.setdefault("resource_type", ResourceType.RAW_MATERIAL)
        values.setdefault("capacity", 1.0)

        return values

    def can_allocate(self, required_capacity: float) -> bool:
        """Check if resource can allocate required capacity."""
        return (
            self.get_available_capacity() >= required_capacity
            and self.status == ResourceStatus.AVAILABLE
        )

    def is_maintenance_due(self) -> bool:
        """Check if maintenance is due."""
        if not self.last_maintenance:
            return False

        from datetime import timedelta

        next_due = self.last_maintenance + timedelta(
            days=self.maintenance_interval_days
        )
        return datetime.now(UTC) >= next_due

    def allocate(self, capacity: float) -> bool:
        """Allocate capacity from resource."""
        if not self.can_allocate(capacity):
            return False

        self.current_utilization += capacity / self.capacity
        if self.current_utilization >= self.max_utilization * 0.9:  # 90% threshold
            self.status = ResourceStatus.RESERVED

        self.updated_at = datetime.now(UTC)
        return True

    # Legacy compatibility properties
    @property
    def quantity(self) -> float:
        return float(self.capacity)

    @property
    def unit(self) -> str:
        return self.location

    @property
    def cost_per_unit(self) -> Optional[float]:
        return self.cost_per_hour

    def release(self, capacity: float) -> None:
        """Release allocated capacity."""
        self.current_utilization -= capacity / self.capacity
        self.current_utilization = max(0, self.current_utilization)

        if self.current_utilization < self.max_utilization * 0.9:
            self.status = ResourceStatus.AVAILABLE

        self.updated_at = datetime.now(UTC)


class ResourceAllocation(BaseModel):
    """Model representing allocation of resources to tasks or workflows."""

    model_config = ConfigDict(from_attributes=True)

    allocation_id: UUID = Field(
        default_factory=uuid4, description="Unique allocation identifier"
    )
    # Accept string ids from legacy code/tests
    resource_id: str = Field(..., description="Resource being allocated")
    workflow_id: Optional[str] = Field(None, description="Workflow/project using the resource")
    task_id: Optional[str] = Field(
        default=None, description="Specific task using the resource"
    )

    # Allocation details
    allocated_capacity: float = Field(
        ..., gt=0, description="Amount of capacity allocated"
    )
    allocation_start: datetime = Field(..., description="Allocation start time")
    allocation_end: Optional[datetime] = Field(
        default=None, description="Allocation end time"
    )

    # Usage tracking
    actual_usage_start: Optional[datetime] = Field(
        default=None, description="Actual usage start time"
    )
    actual_usage_end: Optional[datetime] = Field(
        default=None, description="Actual usage end time"
    )
    actual_capacity_used: Optional[float] = Field(
        default=None, ge=0, description="Actual capacity used"
    )

    # Status
    status: str = Field(default="scheduled", description="Allocation status")
    is_confirmed: bool = Field(
        default=False, description="Whether allocation is confirmed"
    )

    # Cost and billing
    estimated_cost: Optional[float] = Field(
        default=None, ge=0, description="Estimated cost"
    )
    actual_cost: Optional[float] = Field(default=None, ge=0, description="Actual cost")
    billing_reference: Optional[str] = Field(
        default=None, description="Billing reference"
    )

    # Metadata
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Last update timestamp"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    @model_validator(mode="before")
    @classmethod
    def _map_legacy_allocation_inputs(cls, values: dict) -> dict:
        """Map legacy ResourceAllocation-like inputs from ResourceManagerAgent/tests.

        Supports keys: `project_id` -> `workflow_id`, `quantity` -> `allocated_capacity`,
        `allocation_date` or `start_time` -> `allocation_start`, `cost` -> `estimated_cost`.
        """
        if not isinstance(values, dict):
            return values

        if "project_id" in values and "workflow_id" not in values:
            values["workflow_id"] = values.pop("project_id")

        if "quantity" in values and "allocated_capacity" not in values:
            try:
                values["allocated_capacity"] = float(values.pop("quantity"))
            except Exception:
                pass

        # Map allocation_date/start_time strings to allocation_start
        if "allocation_date" in values and "allocation_start" not in values:
            values["allocation_start"] = values.pop("allocation_date")
        elif "start_time" in values and "allocation_start" not in values:
            values["allocation_start"] = values.get("start_time")

        # Accept resource_id as-is (already string)
        if "resource_id" in values:
            values["resource_id"] = str(values["resource_id"])

        # Provide defaults for required fields if still missing
        values.setdefault("allocated_capacity", 1.0)
        values.setdefault("allocation_start", datetime.now(UTC))

        return values

    @field_validator("allocation_end")
    @classmethod
    def validate_allocation_dates(
        cls, v: Optional[datetime], info
    ) -> Optional[datetime]:
        """Validate allocation dates are logical."""
        if v is not None and "allocation_start" in info.data:
            allocation_start = info.data["allocation_start"]
            if v <= allocation_start:
                raise ValueError("allocation_end must be after allocation_start")
        return v

    def is_active(self) -> bool:
        """Check if allocation is currently active."""
        now = datetime.now(UTC)

        # If we have actual usage data
        if self.actual_usage_start and not self.actual_usage_end:
            return True

        # If we only have scheduled times
        if self.allocation_start <= now and (
            self.allocation_end is None or now <= self.allocation_end
        ):
            return self.status not in ["cancelled", "completed"]

        return False

    def get_duration_hours(self) -> Optional[float]:
        """Get allocation duration in hours."""
        if self.actual_usage_start and self.actual_usage_end:
            duration = self.actual_usage_end - self.actual_usage_start
            return duration.total_seconds() / 3600

        if self.allocation_start and self.allocation_end:
            duration = self.allocation_end - self.allocation_start
            return duration.total_seconds() / 3600

        return None

    def complete_allocation(self, actual_capacity_used: Optional[float] = None) -> None:
        """Mark allocation as completed."""
        if not self.actual_usage_end:
            self.actual_usage_end = datetime.now(UTC)

        if actual_capacity_used is not None:
            self.actual_capacity_used = actual_capacity_used

        self.status = "completed"
        self.updated_at = datetime.now(UTC)

    def cancel_allocation(self) -> None:
        """Cancel the allocation."""
        self.status = "cancelled"
        if not self.actual_usage_end:
            self.actual_usage_end = datetime.now(UTC)
        self.updated_at = datetime.now(UTC)


class Constraint(BaseModel):
    """Model representing constraints that must be satisfied in the supply chain."""

    model_config = ConfigDict(from_attributes=True)

    constraint_id: UUID = Field(
        default_factory=uuid4, description="Unique constraint identifier"
    )
    # Make fields optional/compatible with older test inputs
    name: str = Field(default="Unnamed Constraint", description="Constraint name")
    constraint_type: ConstraintType = Field(
        default=ConstraintType.CAPACITY, description="Type of constraint"
    )
    description: str = Field(default="", description="Detailed description")

    # Constraint specification
    condition: str = Field(
        ..., description="Constraint condition (e.g., 'capacity <= 100')"
    )
    parameters: Dict[str, Any] = Field(
        default_factory=dict, description="Constraint parameters"
    )
    is_hard_constraint: bool = Field(
        default=True, description="Whether constraint is hard (must satisfy)"
    )

    # Application scope
    applies_to_resource_types: List[ResourceType] = Field(
        default_factory=list, description="Resource types this constraint applies to"
    )
    applies_to_workflow_stages: List[str] = Field(
        default_factory=list, description="Workflow stages this constraint applies to"
    )

    # Validation
    validation_function: Optional[str] = Field(
        default=None, description="Python code for custom validation (as string)"
    )
    error_message: str = Field(
        default="Constraint violation",
        description="Error message when constraint is violated",
    )

    # Metadata
    priority: int = Field(
        default=1, ge=1, le=5, description="Constraint priority (1-5)"
    )
    is_active: bool = Field(default=True, description="Whether constraint is active")
    created_by: str = Field(default="system", description="Creator of the constraint")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Last update timestamp"
    )

    @field_validator("condition")
    @classmethod
    def validate_condition(cls, v: str) -> str:
        """Validate constraint condition syntax."""
        # Allow empty/no-condition constraints (compatibility)
        if not v:
            return v

        # Basic validation - check for common operators
        operators = [
            "<=",
            ">=",
            "<",
            ">",
            "==",
            "!=",
            " in ",
            " not in ",
            " and ",
            " or ",
        ]
        if not any(op in v for op in operators):
            raise ValueError(
                f"Constraint condition must contain a comparison operator: {operators}"
            )

        # Check for potentially dangerous code (basic security check)
        dangerous_keywords = [
            "import",
            "exec",
            "eval",
            "__",
            "open",
            "os.",
            "sys.",
            "subprocess",
        ]
        for keyword in dangerous_keywords:
            if keyword in v.lower():
                raise ValueError(
                    f"Constraint condition contains potentially dangerous keyword: {keyword}"
                )

        return v

    @model_validator(mode="before")
    @classmethod
    def _map_legacy_constraint_inputs(cls, values: dict) -> dict:
        """Accept legacy constraint shapes used elsewhere in the codebase/tests.

        Maps keys like `type`, `value`, and `unit` into the current model fields.
        """
        if not isinstance(values, dict):
            return values

        # Map legacy `type` -> `constraint_type`
        if "type" in values and "constraint_type" not in values:
            try:
                ct = values.pop("type")
                ct_val = ct.value if hasattr(ct, "value") else str(ct)
                ct_val = str(ct_val).lower()
                # Map some legacy values to current enum when possible
                if ct_val not in {v.value for v in ConstraintType}:
                    # Common legacy mappings
                    legacy_map = {
                        "budget": "cost",
                        "regulatory": "compliance",
                        "technical": "quality",
                    }
                    ct_val = legacy_map.get(ct_val, "cost")
                values["constraint_type"] = ConstraintType(ct_val)
            except Exception:
                values["constraint_type"] = ConstraintType.CAPACITY

        # Map a simple `value`/`unit` pair into parameters
        if "value" in values:
            params = values.get("parameters", {}) or {}
            params.setdefault("value", values.pop("value"))
            if "unit" in values:
                params.setdefault("unit", values.pop("unit"))
            values["parameters"] = params

        # Ensure condition exists (some code constructs constraints without a condition)
        values.setdefault("condition", "")

        return values

    def evaluate(self, context: Dict[str, Any]) -> bool:
        """Evaluate constraint against given context using safe evaluation."""
        import ast

        try:
            # Safe operators only - no eval()

            # Replace parameter placeholders with actual values
            condition = self.condition
            namespace = {**context, **self.parameters}

            for key, value in namespace.items():
                condition = condition.replace(f"${key}", repr(value))

            # Parse as AST and validate only safe operations
            try:
                tree = ast.parse(condition, mode="eval")
                # Only allow Compare, BoolOp, Name, Constant nodes
                for node in ast.walk(tree):
                    if not isinstance(
                        node,
                        (
                            ast.Compare,
                            ast.BoolOp,
                            ast.Name,
                            ast.Constant,
                            ast.Load,
                            ast.Expression,
                            ast.Eq,
                            ast.NotEq,
                            ast.Lt,
                            ast.LtE,
                            ast.Gt,
                            ast.GtE,
                            ast.In,
                            ast.NotIn,
                            ast.And,
                            ast.Or,
                        ),
                    ):
                        raise ValueError(
                            f"Unsafe operation in condition: {node.__class__.__name__}"
                        )
            except SyntaxError as e:
                raise ValueError(f"Invalid condition syntax: {str(e)}")

            # Use compile with restricted builtins
            code = compile(tree, "<string>", "eval")
            result = eval(code, {"__builtins__": {}}, namespace)

            if not isinstance(result, bool):
                raise ValueError(
                    f"Constraint condition must evaluate to bool, got {type(result).__name__}"
                )

            return result

        except Exception as e:
            raise ValueError(f"Failed to evaluate constraint '{self.name}': {str(e)}")

    def check_violation(self, context: Dict[str, Any]) -> Optional[str]:
        """Check if constraint is violated, return error message if so."""
        try:
            if not self.evaluate(context):
                return self.error_message
        except ValueError as e:
            return f"Constraint evaluation error: {str(e)}"

        return None


class TestResult(BaseModel):
    """Model representing results of test runs for validation."""

    model_config = ConfigDict(from_attributes=True)

    test_id: UUID = Field(default_factory=uuid4, description="Unique test identifier")
    test_name: str = Field(..., description="Name of the test")
    test_type: str = Field(
        ..., description="Type of test (e.g., 'quality', 'performance', 'compliance')"
    )

    # Test subject
    subject_type: str = Field(..., description="Type of subject being tested")
    subject_id: str = Field(..., description="Identifier of subject being tested")
    subject_version: Optional[str] = Field(
        default=None, description="Version of subject"
    )

    # Test execution
    test_status: TestStatus = Field(
        default=TestStatus.SCHEDULED, description="Current test status"
    )
    scheduled_start: Optional[datetime] = Field(
        default=None, description="Scheduled start time"
    )
    actual_start: Optional[datetime] = Field(
        default=None, description="Actual start time"
    )
    actual_end: Optional[datetime] = Field(default=None, description="Actual end time")

    # Test configuration
    test_parameters: Dict[str, Any] = Field(
        default_factory=dict, description="Test parameters"
    )
    test_environment: Dict[str, Any] = Field(
        default_factory=dict, description="Test environment details"
    )
    test_standards: List[str] = Field(
        default_factory=list, description="Standards this test validates against"
    )

    # Results
    results: Dict[str, Any] = Field(
        default_factory=dict, description="Test results data"
    )
    metrics: Dict[str, float] = Field(
        default_factory=dict, description="Key performance metrics"
    )
    passed: Optional[bool] = Field(default=None, description="Whether test passed")

    # Issues and artifacts
    issues_found: List[Dict[str, Any]] = Field(
        default_factory=list, description="Issues found during test"
    )
    artifacts: List[Dict[str, str]] = Field(
        default_factory=list, description="Test artifacts (logs, reports)"
    )

    # Validation
    validated_by: Optional[str] = Field(
        default=None, description="Who validated the test results"
    )
    validation_date: Optional[datetime] = Field(
        default=None, description="When results were validated"
    )

    # Metadata
    test_engineer: Optional[EmailStr] = Field(
        default=None, description="Test engineer email"
    )
    remarks: Optional[str] = Field(default=None, description="Additional remarks")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Last update timestamp"
    )

    @field_validator("metrics")
    @classmethod
    def validate_metrics(cls, v: Dict[str, float]) -> Dict[str, float]:
        """Validate metrics values."""
        for key, value in v.items():
            if not isinstance(value, (int, float)):
                raise ValueError(
                    f"Metric '{key}' must be a number, got {type(value).__name__}"
                )
        return v

    @field_validator("actual_end")
    @classmethod
    def validate_test_dates(cls, v: Optional[datetime], info) -> Optional[datetime]:
        """Validate test dates are logical."""
        if v is not None and "actual_start" in info.data:
            actual_start = info.data["actual_start"]
            if actual_start and v <= actual_start:
                raise ValueError("actual_end must be after actual_start")
        return v

    def get_duration_minutes(self) -> Optional[float]:
        """Get test duration in minutes."""
        if self.actual_start and self.actual_end:
            duration = self.actual_end - self.actual_start
            return duration.total_seconds() / 60
        return None

    def add_result(self, key: str, value: Any) -> None:
        """Add a test result."""
        self.results[key] = value
        self.updated_at = datetime.now(UTC)

    def add_metric(self, key: str, value: float) -> None:
        """Add a performance metric."""
        self.metrics[key] = value
        self.updated_at = datetime.now(UTC)

    def add_issue(
        self, severity: str, description: str, details: Optional[Dict[str, Any]] = None
    ) -> None:
        """Add an issue found during testing."""
        issue = {
            "severity": severity,
            "description": description,
            "timestamp": datetime.now(UTC),
            "details": details or {},
        }
        self.issues_found.append(issue)
        self.updated_at = datetime.now(UTC)

    def calculate_pass_fail(self, pass_criteria: Dict[str, Any]) -> bool:
        """Calculate pass/fail based on criteria."""
        # Check metrics against criteria
        for metric, criteria in pass_criteria.items():
            if metric in self.metrics:
                value = self.metrics[metric]

                if isinstance(criteria, dict):
                    # Complex criteria with min/max
                    if "min" in criteria and value < criteria["min"]:
                        return False
                    if "max" in criteria and value > criteria["max"]:
                        return False
                    if "equals" in criteria and value != criteria["equals"]:
                        return False
                elif isinstance(criteria, (int, float)):
                    # Simple threshold
                    if value < criteria:
                        return False

        # Check if any critical issues were found
        critical_issues = [
            i for i in self.issues_found if i.get("severity") == "critical"
        ]
        if critical_issues:
            return False

        return True

    def complete_test(
        self,
        passed: Optional[bool] = None,
        pass_criteria: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Complete the test run."""
        self.actual_end = datetime.now(UTC)

        if passed is None and pass_criteria:
            self.passed = self.calculate_pass_fail(pass_criteria)
        else:
            self.passed = passed if passed is not None else True

        self.test_status = TestStatus.PASSED if self.passed else TestStatus.FAILED
        self.updated_at = datetime.now(UTC)


class QualityMetric(BaseModel):
    """Detailed quality metric for validation."""

    model_config = ConfigDict(from_attributes=True)

    metric_name: str = Field(..., description="Name of the quality metric")
    metric_value: float = Field(..., description="Value of the metric")
    unit: Optional[str] = Field(default=None, description="Unit of measurement")
    min_threshold: Optional[float] = Field(
        default=None, description="Minimum acceptable value"
    )
    max_threshold: Optional[float] = Field(
        default=None, description="Maximum acceptable value"
    )
    target_value: Optional[float] = Field(
        default=None, description="Target/ideal value"
    )

    # Measurement Details
    measurement_method: str = Field(
        default="automated", description="How metric was measured"
    )
    measurement_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="When measurement was taken",
    )
    sample_size: Optional[int] = Field(
        default=None, description="Sample size for statistical metrics"
    )
    confidence_interval: Optional[tuple[float, float]] = Field(
        default=None, description="Confidence interval (lower, upper)"
    )

    # Evaluation
    meets_standard: bool = Field(
        ..., description="Whether metric meets quality standard"
    )
    severity: str = Field(
        default="medium",
        description="Severity if metric fails (low, medium, high, critical)",
    )

    # Context
    related_checks: List[str] = Field(
        default_factory=list, description="Related validation checks"
    )
    improvement_suggestions: List[str] = Field(
        default_factory=list, description="Suggestions for improvement"
    )

    # Metadata
    source: str = Field(default="system", description="Source of the metric")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")

    @field_validator("severity")
    @classmethod
    def validate_severity(cls, v: str) -> str:
        """Validate severity level."""
        valid_severities = ["low", "medium", "high", "critical"]
        if v.lower() not in valid_severities:
            raise ValueError(f"Severity must be one of: {valid_severities}")
        return v.lower()

    @field_validator("confidence_interval")
    @classmethod
    def validate_confidence_interval(
        cls, v: Optional[tuple[float, float]]
    ) -> Optional[tuple[float, float]]:
        """Validate confidence interval."""
        if v is not None:
            lower, upper = v
            if lower >= upper:
                raise ValueError("Lower bound must be less than upper bound")
            if not (0 <= lower <= 100 and 0 <= upper <= 100):
                raise ValueError("Confidence interval bounds must be between 0 and 100")
        return v

    def is_within_thresholds(self) -> bool:
        """Check if metric value is within acceptable thresholds."""
        if self.min_threshold is not None and self.metric_value < self.min_threshold:
            return False
        if self.max_threshold is not None and self.metric_value > self.max_threshold:
            return False
        return True

    def calculate_deviation(self) -> Optional[float]:
        """Calculate deviation from target value."""
        if self.target_value is not None:
            return abs(self.metric_value - self.target_value)
        return None

    def get_evaluation(self) -> Dict[str, Any]:
        """Get comprehensive evaluation of the metric."""
        deviation = self.calculate_deviation()

        evaluation = {
            "metric_name": self.metric_name,
            "current_value": self.metric_value,
            "meets_standard": self.meets_standard,
            "within_thresholds": self.is_within_thresholds(),
            "severity": self.severity,
        }

        if deviation is not None:
            evaluation["deviation_from_target"] = deviation

        if self.target_value is not None:
            evaluation["target_value"] = self.target_value

        if self.min_threshold is not None:
            evaluation["min_threshold"] = self.min_threshold

        if self.max_threshold is not None:
            evaluation["max_threshold"] = self.max_threshold

        return evaluation


class ValidationResult(BaseModel):
    """Result of validation checks."""

    model_config = ConfigDict(from_attributes=True)

    validation_id: UUID = Field(
        default_factory=uuid4, description="Unique validation identifier"
    )
    # Accept both legacy and newer field names used across agents/tests
    item_type: Optional[str] = Field(
        default=None,
        description="Type of item being validated (BOM, Supplier, PO, etc.)",
    )
    item_id: Optional[str] = Field(
        default=None, description="Identifier of the item being validated"
    )

    # Validation Status (allow missing and map from `quality_score` when provided)
    is_valid: Optional[bool] = Field(
        default=None, description="Overall validation status"
    )
    validation_score: Optional[float] = Field(
        default=None, ge=0, le=100, description="Validation score (0-100)"
    )
    # Compatibility fields from ValidatorAgent
    agent_type: Optional[str] = Field(default=None)
    agent_name: Optional[str] = Field(default=None)
    validation_type: Optional[str] = Field(default=None)
    overall_status: Optional[str] = Field(default=None)
    validation_results_raw: Optional[List[Dict[str, Any]]] = Field(default=None)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    validation_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="When validation was performed",
    )

    # Detailed Results
    checks_performed: List[str] = Field(
        default_factory=list, description="List of checks performed"
    )
    passed_checks: List[str] = Field(
        default_factory=list, description="List of checks that passed"
    )
    failed_checks: List[str] = Field(
        default_factory=list, description="List of checks that failed"
    )
    warnings: List[str] = Field(default_factory=list, description="Validation warnings")

    # Compliance Information
    standards_applied: List[str] = Field(
        default_factory=lambda: ["AS9100", "ISO9001", "AeroSpec2023"],
        description="Standards used for validation",
    )
    compliance_status: Dict[str, bool] = Field(
        default_factory=dict, description="Compliance status for each standard"
    )

    # Resource Validation
    resource_references: List[str] = Field(
        default_factory=list,
        description="References to resources/test runs used for validation",
    )
    resource_match_score: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
        description="Score for matching against resources (0-100)",
    )

    # Quality Metrics
    quality_metrics: Dict[str, QualityMetric] = Field(
        default_factory=dict, description="Detailed quality metrics"
    )

    # Recommendations
    recommendations: List[str] = Field(
        default_factory=list, description="Recommendations for improvement"
    )
    critical_issues: List[str] = Field(
        default_factory=list, description="Critical issues that must be addressed"
    )

    # Metadata
    validated_by: str = Field(
        default="system", description="System or user that performed validation"
    )
    validation_duration: float = Field(
        default=0.0, description="Validation duration in seconds"
    )
    confidence_level: float = Field(
        default=0.95, ge=0, le=1, description="Confidence in validation results"
    )

    @model_validator(mode="before")
    @classmethod
    def _map_legacy_inputs(cls, values: dict) -> dict:
        """Map legacy ValidatorAgent inputs to this ValidationResult shape."""
        if not isinstance(values, dict):
            return values

        # Map agent fields to item fields when present
        if "agent_type" in values and "item_type" not in values:
            values["item_type"] = values.get("agent_type")
        if "agent_name" in values and "item_id" not in values:
            values["item_id"] = values.get("agent_name")

        # Map quality_score -> validation_score
        if "quality_score" in values and "validation_score" not in values:
            try:
                values["validation_score"] = float(values.pop("quality_score"))
            except Exception:
                values["validation_score"] = None

        # Map validation_results -> validation_results_raw
        if "validation_results" in values and "validation_results_raw" not in values:
            values["validation_results_raw"] = values.get("validation_results")

        # Determine is_valid if not provided
        if "is_valid" not in values:
            if values.get("overall_status"):
                values["is_valid"] = values.get("overall_status") == "valid"
            elif values.get("validation_score") is not None:
                values["is_valid"] = values.get("validation_score") >= 70
            else:
                values.setdefault("is_valid", True)

        return values

    @field_validator("validation_score")
    @classmethod
    def validate_score(cls, v: float, info) -> float:
        """Validate that score matches passed/failed checks ratio if provided."""
        if "passed_checks" in info.data and "failed_checks" in info.data:
            passed = len(info.data["passed_checks"])
            failed = len(info.data["failed_checks"])
            total = passed + failed
            if total > 0:
                calculated_score = (passed / total) * 100
                # Allow small deviation for weighted checks
                if abs(v - calculated_score) > 10:
                    raise ValueError(
                        f"Validation score {v} doesn't match passed/failed ratio"
                    )
        return v

    def add_check_result(
        self, check_name: str, passed: bool, details: str = ""
    ) -> None:
        """Add a check result to validation."""
        self.checks_performed.append(check_name)
        if passed:
            self.passed_checks.append(
                f"{check_name}: {details}" if details else check_name
            )
        else:
            self.failed_checks.append(
                f"{check_name}: {details}" if details else check_name
            )

        # Recalculate score
        if self.checks_performed:
            self.validation_score = (
                len(self.passed_checks) / len(self.checks_performed)
            ) * 100

    def add_warning(self, warning: str) -> None:
        """Add a validation warning."""
        self.warnings.append(warning)

    def add_recommendation(self, recommendation: str) -> None:
        """Add a recommendation."""
        self.recommendations.append(recommendation)

    def add_critical_issue(self, issue: str) -> None:
        """Add a critical issue."""
        self.critical_issues.append(issue)
        self.is_valid = False

    def get_summary(self) -> Dict[str, Any]:
        """Get validation summary."""
        return {
            "is_valid": self.is_valid,
            "score": self.validation_score,
            "total_checks": len(self.checks_performed),
            "passed_checks": len(self.passed_checks),
            "failed_checks": len(self.failed_checks),
            "warnings": len(self.warnings),
            "critical_issues": len(self.critical_issues),
            "confidence": self.confidence_level,
        }


class QualityMetric(BaseModel):
    """Detailed quality metric for validation."""

    model_config = ConfigDict(from_attributes=True)

    metric_name: str = Field(..., description="Name of the quality metric")
    metric_value: float = Field(..., description="Value of the metric")
    unit: Optional[str] = Field(default=None, description="Unit of measurement")
    min_threshold: Optional[float] = Field(
        default=None, description="Minimum acceptable value"
    )
    max_threshold: Optional[float] = Field(
        default=None, description="Maximum acceptable value"
    )
    target_value: Optional[float] = Field(
        default=None, description="Target/ideal value"
    )

    # Measurement Details
    measurement_method: str = Field(
        default="automated", description="How metric was measured"
    )
    measurement_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="When measurement was taken",
    )
    sample_size: Optional[int] = Field(
        default=None, description="Sample size for statistical metrics"
    )
    confidence_interval: Optional[tuple[float, float]] = Field(
        default=None, description="Confidence interval (lower, upper)"
    )

    # Evaluation
    meets_standard: bool = Field(
        ..., description="Whether metric meets quality standard"
    )
    severity: str = Field(
        default="medium",
        description="Severity if metric fails (low, medium, high, critical)",
    )

    # Context
    related_checks: List[str] = Field(
        default_factory=list, description="Related validation checks"
    )
    improvement_suggestions: List[str] = Field(
        default_factory=list, description="Suggestions for improvement"
    )

    # Metadata
    source: str = Field(default="system", description="Source of the metric")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")

    @field_validator("severity")
    @classmethod
    def validate_severity(cls, v: str) -> str:
        """Validate severity level."""
        valid_severities = ["low", "medium", "high", "critical"]
        if v.lower() not in valid_severities:
            raise ValueError(f"Severity must be one of: {valid_severities}")
        return v.lower()

    @field_validator("confidence_interval")
    @classmethod
    def validate_confidence_interval(
        cls, v: Optional[tuple[float, float]]
    ) -> Optional[tuple[float, float]]:
        """Validate confidence interval."""
        if v is not None:
            lower, upper = v
            if lower >= upper:
                raise ValueError("Lower bound must be less than upper bound")
            if not (0 <= lower <= 100 and 0 <= upper <= 100):
                raise ValueError("Confidence interval bounds must be between 0 and 100")
        return v

    def is_within_thresholds(self) -> bool:
        """Check if metric value is within acceptable thresholds."""
        if self.min_threshold is not None and self.metric_value < self.min_threshold:
            return False
        if self.max_threshold is not None and self.metric_value > self.max_threshold:
            return False
        return True

    def calculate_deviation(self) -> Optional[float]:
        """Calculate deviation from target value."""
        if self.target_value is not None:
            return abs(self.metric_value - self.target_value)
        return None

    def get_evaluation(self) -> Dict[str, Any]:
        """Get comprehensive evaluation of the metric."""
        deviation = self.calculate_deviation()

        evaluation = {
            "metric_name": self.metric_name,
            "current_value": self.metric_value,
            "meets_standard": self.meets_standard,
            "within_thresholds": self.is_within_thresholds(),
            "severity": self.severity,
        }

        if deviation is not None:
            evaluation["deviation_from_target"] = deviation

        if self.target_value is not None:
            evaluation["target_value"] = self.target_value

        if self.min_threshold is not None:
            evaluation["min_threshold"] = self.min_threshold

        if self.max_threshold is not None:
            evaluation["max_threshold"] = self.max_threshold

        return evaluation
