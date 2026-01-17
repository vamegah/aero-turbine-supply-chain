"""
Purchase Order data structures for aerospace supply chain.
"""

from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import ConfigDict, Field, model_validator

from .schemas import AuditMixin, BaseModel, PriorityEnum


class POStatus(str, Enum):
    """Purchase Order status enumeration."""

    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    SENT_TO_SUPPLIER = "sent_to_supplier"
    ACKNOWLEDGED = "acknowledged"
    PARTIALLY_RECEIVED = "partially_received"
    RECEIVED = "received"
    INSPECTED = "inspected"
    CLOSED = "closed"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class POItem(AuditMixin):
    """Individual item in a Purchase Order."""

    id: str = Field(default_factory=lambda: f"POI_{uuid4().hex[:8].upper()}")
    line_number: int = Field(..., ge=1, description="Line number in PO")
    part_number: str = Field(..., description="Part number")
    description: str = Field(..., description="Item description")

    # Quantity Information
    quantity_ordered: int = Field(..., ge=1, description="Quantity ordered")
    quantity_received: int = Field(default=0, ge=0, description="Quantity received")
    quantity_inspected: int = Field(default=0, ge=0, description="Quantity inspected")
    quantity_accepted: int = Field(default=0, ge=0, description="Quantity accepted")
    quantity_rejected: int = Field(default=0, ge=0, description="Quantity rejected")

    # Pricing Information
    unit_price: Decimal = Field(..., gt=0, description="Unit price")
    currency: str = Field(default="USD", description="Currency")
    discount_percentage: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)
    tax_percentage: Decimal = Field(default=Decimal("0.00"), ge=0)

    # Delivery Information
    requested_delivery_date: Optional[datetime] = None
    promised_delivery_date: Optional[datetime] = None
    actual_delivery_date: Optional[datetime] = None
    lead_time_days: int = Field(default=30, ge=0)

    # Specifications
    specifications: Dict[str, Any] = Field(default_factory=dict)
    quality_requirements: List[str] = Field(default_factory=list)
    inspection_requirements: List[str] = Field(default_factory=list)

    # Status
    status: str = Field(default="pending")
    inspection_status: Optional[str] = None
    rejection_reason: Optional[str] = None

    # Relationships
    inventory_item_id: Optional[str] = None
    bom_component_id: Optional[str] = None

    @property
    def extended_price(self) -> Decimal:
        """Calculate extended price (quantity * unit price)."""
        return self.unit_price * Decimal(str(self.quantity_ordered))

    @property
    def discount_amount(self) -> Decimal:
        """Calculate discount amount."""
        return (self.extended_price * self.discount_percentage) / Decimal("100")

    @property
    def subtotal(self) -> Decimal:
        """Calculate subtotal (extended price - discount)."""
        return self.extended_price - self.discount_amount

    @property
    def tax_amount(self) -> Decimal:
        """Calculate tax amount."""
        return (self.subtotal * self.tax_percentage) / Decimal("100")

    @property
    def total_price(self) -> Decimal:
        """Calculate total price including tax."""
        return self.subtotal + self.tax_amount

    @property
    def quantity_outstanding(self) -> int:
        """Calculate quantity still outstanding."""
        return self.quantity_ordered - self.quantity_received

    @property
    def is_complete(self) -> bool:
        """Check if item is completely received."""
        return self.quantity_ordered == self.quantity_received

    @property
    def is_overdue(self) -> bool:
        """Check if item delivery is overdue."""
        if not self.promised_delivery_date:
            return False
        # Coerce naive promised_delivery_date to UTC to avoid TypeError
        promised = self.promised_delivery_date
        if promised.tzinfo is None:
            promised = promised.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) > promised

    def receive(self, quantity: int, inspection_passed: bool = True) -> None:
        """Receive quantity and update status."""
        if quantity <= 0 or quantity > self.quantity_outstanding:
            raise ValueError(f"Cannot receive {quantity} units")

        self.quantity_received += quantity
        self.quantity_inspected += quantity

        if inspection_passed:
            self.quantity_accepted += quantity
        else:
            self.quantity_rejected += quantity
            self.rejection_reason = "Failed inspection"

        self.actual_delivery_date = datetime.now(timezone.utc)

        # Update status
        if self.quantity_outstanding == 0:
            self.status = "received"
        else:
            self.status = "partially_received"


class PurchaseOrder(AuditMixin):
    """Purchase Order for aerospace components."""

    id: str = Field(default_factory=lambda: f"PO_{uuid4().hex[:8].upper()}")
    po_number: str = Field(..., description="Purchase Order number")
    reference_number: Optional[str] = None

    # Supplier Information
    supplier_id: str = Field(..., description="Supplier ID")
    supplier_code: str = Field(..., description="Supplier code")
    supplier_name: str = Field(..., description="Supplier name")
    supplier_contact: Optional[str] = None
    supplier_email: Optional[str] = None
    supplier_phone: Optional[str] = None

    # Buyer Information
    buyer_id: str = Field(..., description="Buyer/Requester ID")
    buyer_name: str = Field(..., description="Buyer name")
    buyer_department: Optional[str] = None
    buyer_email: Optional[str] = None

    # Order Information
    items: List[POItem] = Field(default_factory=list)
    priority: PriorityEnum = Field(default=PriorityEnum.MEDIUM)
    status: POStatus = Field(default=POStatus.DRAFT)

    # Dates
    order_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expected_delivery_date: Optional[datetime] = None
    actual_delivery_date: Optional[datetime] = None

    # Shipping Information
    ship_to_address: Optional[str] = None
    ship_to_warehouse: Optional[str] = None
    shipping_method: Optional[str] = None
    shipping_terms: Optional[str] = None
    shipping_carrier: Optional[str] = None
    tracking_number: Optional[str] = None

    # Payment Information
    payment_terms: str = Field(default="Net 30")
    currency: str = Field(default="USD")
    total_amount: Decimal = Field(default=Decimal("0.00"))
    tax_total: Decimal = Field(default=Decimal("0.00"))
    shipping_cost: Decimal = Field(default=Decimal("0.00"))
    discount_total: Decimal = Field(default=Decimal("0.00"))
    grand_total: Decimal = Field(default=Decimal("0.00"))

    # Approval Information
    approver_id: Optional[str] = None
    approver_name: Optional[str] = None
    approval_date: Optional[datetime] = None
    approval_notes: Optional[str] = None

    # Project/Order Relationships
    project_id: Optional[str] = None
    project_name: Optional[str] = None
    bom_id: Optional[str] = None
    sales_order_id: Optional[str] = None

    # Quality and Compliance
    quality_requirements: List[str] = Field(default_factory=list)
    inspection_required: bool = Field(default=True)
    certification_required: bool = Field(default=True)

    # Status Tracking
    is_urgent: bool = Field(default=False)
    is_rush: bool = Field(default=False)
    is_confirmed: bool = Field(default=False)
    is_closed: bool = Field(default=False)

    # Communication
    notes: Optional[str] = None
    special_instructions: Optional[str] = None
    delivery_instructions: Optional[str] = None

    # Audit Trail
    last_status_change_date: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    status_change_reason: Optional[str] = None

    @property
    def item_count(self) -> int:
        """Get total number of items in PO."""
        return len(self.items)

    @property
    def total_quantity_ordered(self) -> int:
        """Get total quantity ordered across all items."""
        return sum(item.quantity_ordered for item in self.items)

    @property
    def total_quantity_received(self) -> int:
        """Get total quantity received across all items."""
        return sum(item.quantity_received for item in self.items)

    @property
    def total_quantity_outstanding(self) -> int:
        """Get total quantity outstanding across all items."""
        return sum(item.quantity_outstanding for item in self.items)

    @property
    def completion_percentage(self) -> Decimal:
        """Calculate overall completion percentage."""
        if self.total_quantity_ordered == 0:
            return Decimal("0.00")
        return (
            Decimal(str(self.total_quantity_received))
            / Decimal(str(self.total_quantity_ordered))
        ) * 100

    @property
    def is_overdue(self) -> bool:
        """Check if any items are overdue."""
        return any(item.is_overdue for item in self.items)

    @property
    def is_complete(self) -> bool:
        """Check if PO is completely received."""
        return all(item.is_complete for item in self.items)

    def calculate_totals(self) -> Dict[str, Decimal]:
        """Calculate all financial totals."""
        subtotal = Decimal("0.00")
        discount_total = Decimal("0.00")
        tax_total = Decimal("0.00")

        for item in self.items:
            subtotal += item.subtotal
            discount_total += item.discount_amount
            tax_total += item.tax_amount

        # Update instance variables
        self.total_amount = subtotal
        self.discount_total = discount_total
        self.tax_total = tax_total
        self.grand_total = subtotal + self.shipping_cost - discount_total + tax_total

        return {
            "subtotal": subtotal,
            "discount_total": discount_total,
            "tax_total": tax_total,
            "shipping_cost": self.shipping_cost,
            "grand_total": self.grand_total,
        }

    def add_item(self, item: POItem) -> None:
        """Add an item to the purchase order."""
        # Set line number if not provided
        if not item.line_number:
            item.line_number = len(self.items) + 1

        self.items.append(item)
        self.calculate_totals()

    def remove_item(self, line_number: int) -> bool:
        """Remove an item by line number."""
        for i, item in enumerate(self.items):
            if item.line_number == line_number:
                self.items.pop(i)
                self.calculate_totals()
                return True
        return False

    def update_status(self, new_status: POStatus, reason: Optional[str] = None) -> None:
        """Update PO status with audit trail."""
        self.status = new_status
        self.last_status_change_date = datetime.now(timezone.utc)
        self.status_change_reason = reason

        # Auto-update related flags
        if new_status == POStatus.CLOSED:
            self.is_closed = True
        elif new_status == POStatus.CANCELLED:
            self.is_closed = True

    def get_item_by_part_number(self, part_number: str) -> Optional[POItem]:
        """Get PO item by part number."""
        for item in self.items:
            if item.part_number == part_number:
                return item
        return None

    def get_items_by_status(self, status: str) -> List[POItem]:
        """Get items filtered by status."""
        return [item for item in self.items if item.status == status]

    def to_summary_dict(self) -> Dict[str, Any]:
        """Convert to summary dictionary for quick reference."""
        totals = self.calculate_totals()

        return {
            "po_number": self.po_number,
            "supplier_name": self.supplier_name,
            "status": self.status.value,
            "order_date": self.order_date.isoformat(),
            "expected_delivery_date": (
                self.expected_delivery_date.isoformat()
                if self.expected_delivery_date
                else None
            ),
            "item_count": self.item_count,
            "total_quantity_ordered": self.total_quantity_ordered,
            "total_quantity_received": self.total_quantity_received,
            "completion_percentage": float(self.completion_percentage),
            "grand_total": float(totals["grand_total"]),
            "currency": self.currency,
            "is_overdue": self.is_overdue,
            "is_urgent": self.is_urgent,
            "priority": self.priority.value,
        }


class ApprovalStatus(str, Enum):
    """Approval status for workflow steps."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ESCALATED = "escalated"
    CANCELLED = "cancelled"


class ApprovalLevel(str, Enum):
    """Approval hierarchy levels."""

    TEAM_LEAD = "team_lead"
    DEPARTMENT_MANAGER = "department_manager"
    DIRECTOR = "director"
    VP = "vp"
    CFO = "cfo"
    CEO = "ceo"


class ApprovalStep(BaseModel):
    """Single step in the approval workflow."""

    step_id: UUID = Field(default_factory=uuid4, description="Unique step identifier")
    level: ApprovalLevel = Field(..., description="Approval level")
    approver_id: str = Field(..., description="Approver's user ID or system identifier")
    approver_name: str = Field(..., description="Approver's name")
    approver_role: str = Field(..., description="Approver's role")
    status: ApprovalStatus = Field(
        default=ApprovalStatus.PENDING, description="Current status"
    )
    comments: Optional[str] = Field(default=None, description="Approver comments")
    approved_at: Optional[datetime] = Field(
        default=None, description="When approval was granted/rejected"
    )
    required: bool = Field(default=True, description="Whether this step is required")
    timeout_hours: int = Field(default=24, description="Hours before escalation")
    escalated_to: Optional[ApprovalLevel] = Field(
        default=None, description="Level escalated to if timeout"
    )

    model_config = ConfigDict(from_attributes=True)


class ApprovalWorkflow(BaseModel):
    """Complete approval workflow for a purchase order."""

    workflow_id: UUID = Field(
        default_factory=uuid4, description="Unique workflow identifier"
    )
    po_number: str = Field(..., description="Purchase order number")
    current_step: int = Field(default=0, description="Current step index")
    status: ApprovalStatus = Field(
        default=ApprovalStatus.PENDING, description="Overall workflow status"
    )
    steps: List[ApprovalStep] = Field(
        default_factory=list, description="List of approval steps"
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Workflow creation time"
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Last update time"
    )
    total_steps: int = Field(default=0, description="Total number of steps")
    completed_steps: int = Field(default=0, description="Number of completed steps")
    approval_chain: List[ApprovalLevel] = Field(
        default_factory=list, description="Order of approval levels"
    )

    model_config = ConfigDict(from_attributes=True)

    def __init__(self, **data):
        """Initialize with calculated total_steps."""
        super().__init__(**data)
        if "steps" in data:
            self.total_steps = len(data["steps"])
            self.completed_steps = sum(
                1
                for step in data["steps"]
                if step.status in [ApprovalStatus.APPROVED, ApprovalStatus.REJECTED]
            )

    def add_step(self, step: ApprovalStep) -> None:
        """Add a new step to the workflow."""
        self.steps.append(step)
        self.total_steps = len(self.steps)
        self.updated_at = datetime.now(UTC)

    def approve_step(
        self, step_index: int, approver_id: str, comments: Optional[str] = None
    ) -> bool:
        """Approve a specific step."""
        if 0 <= step_index < len(self.steps):
            step = self.steps[step_index]
            if step.status == ApprovalStatus.PENDING:
                step.status = ApprovalStatus.APPROVED
                step.approver_id = approver_id
                step.comments = comments
                step.approved_at = datetime.now(UTC)
                self.current_step = step_index + 1
                self.completed_steps += 1
                self.updated_at = datetime.now(UTC)

                # If all steps approved, update overall status
                if all(s.status == ApprovalStatus.APPROVED for s in self.steps):
                    self.status = ApprovalStatus.APPROVED

                return True
        return False

    def reject_step(self, step_index: int, approver_id: str, comments: str) -> bool:
        """Reject a specific step."""
        if 0 <= step_index < len(self.steps):
            step = self.steps[step_index]
            if step.status == ApprovalStatus.PENDING:
                step.status = ApprovalStatus.REJECTED
                step.approver_id = approver_id
                step.comments = comments
                step.approved_at = datetime.now(UTC)
                self.status = ApprovalStatus.REJECTED
                self.updated_at = datetime.now(UTC)
                return True
        return False

    def escalate_step(self, step_index: int, escalate_to: ApprovalLevel) -> bool:
        """Escalate a step to a higher authority."""
        if 0 <= step_index < len(self.steps):
            step = self.steps[step_index]
            if step.status == ApprovalStatus.PENDING and step.timeout_hours > 0:
                step.escalated_to = escalate_to
                step.status = ApprovalStatus.ESCALATED
                self.updated_at = datetime.now(UTC)
                return True
        return False

    def get_current_step(self) -> Optional[ApprovalStep]:
        """Get the current step to be approved."""
        if self.current_step < len(self.steps):
            return self.steps[self.current_step]
        return None

    def is_complete(self) -> bool:
        """Check if workflow is complete."""
        return self.status in [
            ApprovalStatus.APPROVED,
            ApprovalStatus.REJECTED,
            ApprovalStatus.CANCELLED,
        ]


class PaymentTerms(BaseModel):
    """Payment terms for a purchase order."""

    term_id: UUID = Field(default_factory=uuid4, description="Unique term identifier")
    name: str = Field(..., description="Payment term name (e.g., Net 30, 2% 10 Net 30)")
    code: str = Field(..., description="Payment term code")
    due_days: int = Field(..., ge=0, description="Days until payment is due")
    discount_percentage: Optional[float] = Field(
        default=None, ge=0, le=100, description="Early payment discount percentage"
    )
    discount_days: Optional[int] = Field(
        default=None, ge=0, description="Days within which discount applies"
    )
    description: str = Field(default="", description="Term description")
    is_active: bool = Field(default=True, description="Whether term is active")
    # Legacy/compatibility fields
    late_fee_percent: Optional[float] = Field(
        default=None, ge=0, le=100, description="Legacy late fee percent"
    )

    model_config = ConfigDict(from_attributes=True)

    def calculate_due_date(self, invoice_date: datetime) -> datetime:
        """Calculate payment due date based on invoice date."""

        return invoice_date + timedelta(days=self.due_days)

    def calculate_discount_date(self, invoice_date: datetime) -> Optional[datetime]:
        """Calculate discount deadline date."""
        if self.discount_days:
            from datetime import timedelta

            return invoice_date + timedelta(days=self.discount_days)
        return None

    def calculate_discount_amount(self, invoice_amount: float) -> Optional[float]:
        """Calculate discount amount if applicable."""
        if self.discount_percentage:
            return invoice_amount * (self.discount_percentage / 100)
        return None

    @model_validator(mode="before")
    @classmethod
    def _map_legacy_fields(cls, values: dict) -> dict:
        """Map legacy field names to the current model before validation.

        Supports inputs that use older keys: `terms`, `days`, `discount_terms`,
        and `late_fee_percent` so constructors in other modules/tests remain
        compatible.
        """
        if not isinstance(values, dict):
            return values

        # Map `terms` -> `name`
        if "terms" in values and "name" not in values:
            values["name"] = values.pop("terms")

        # Map `days` -> `due_days`
        if "days" in values and "due_days" not in values:
            values["due_days"] = values.pop("days")

        # Map nested `discount_terms` -> discount_percentage/discount_days
        if "discount_terms" in values and isinstance(values["discount_terms"], dict):
            dt = values.pop("discount_terms")
            if "discount_percent" in dt and "discount_percentage" not in values:
                try:
                    values["discount_percentage"] = float(dt.get("discount_percent"))
                except Exception:
                    values["discount_percentage"] = None
            if "discount_days" in dt and "discount_days" not in values:
                try:
                    values["discount_days"] = int(dt.get("discount_days"))
                except Exception:
                    values["discount_days"] = None

        # If code missing, derive from name
        if "code" not in values and "name" in values:
            values["code"] = str(values["name"]).lower().replace(" ", "_")

        return values


class ShippingMethod(str, Enum):
    """Shipping methods."""

    AIR = "air"
    SEA = "sea"
    GROUND = "ground"
    EXPRESS = "express"
    FREIGHT = "freight"
    COURIER = "courier"


class Incoterms(str, Enum):
    """International Commercial Terms."""

    EXW = "exw"  # Ex Works
    FCA = "fca"  # Free Carrier
    CPT = "cpt"  # Carriage Paid To
    CIP = "cip"  # Carriage and Insurance Paid To
    DAT = "dat"  # Delivered At Terminal
    DAP = "dap"  # Delivered At Place
    DDP = "ddp"  # Delivered Duty Paid
    FAS = "fas"  # Free Alongside Ship
    FOB = "fob"  # Free On Board
    CFR = "cfr"  # Cost and Freight
    CIF = "cif"  # Cost, Insurance and Freight


class ShippingTerms(BaseModel):
    """Shipping terms for a purchase order."""

    shipping_id: UUID = Field(
        default_factory=uuid4, description="Unique shipping identifier"
    )
    method: Optional[ShippingMethod] = Field(
        default=None, description="Shipping method (optional, legacy compatibility)"
    )
    incoterm: Optional[Incoterms] = Field(
        default=None, description="International commercial term"
    )
    estimated_delivery_days: int = Field(
        default=7, ge=1, description="Estimated delivery in days"
    )
    carrier_name: Optional[str] = Field(default=None, description="Carrier name")
    tracking_required: bool = Field(
        default=True, description="Whether tracking is required"
    )
    insurance_required: bool = Field(
        default=True, description="Whether insurance is required"
    )
    insurance_amount: Optional[float] = Field(
        default=None, ge=0, description="Insurance amount"
    )
    shipping_cost: Optional[float] = Field(
        default=None, ge=0, description="Shipping cost"
    )
    packaging_requirements: str = Field(
        default="Standard packaging", description="Packaging requirements"
    )
    handling_instructions: Optional[str] = Field(
        default=None, description="Special handling instructions"
    )
    export_license_required: bool = Field(
        default=False, description="Whether export license is required"
    )
    hazardous_materials: bool = Field(
        default=False, description="Whether materials are hazardous"
    )

    # Legacy/compatibility input fields
    incoterms: Optional[str] = Field(default=None, description="Legacy incoterms")
    location: Optional[str] = Field(default=None, description="Legacy location")
    insurance_by: Optional[str] = Field(
        default=None, description="Legacy insurance party"
    )

    model_config = ConfigDict(from_attributes=True)

    def calculate_estimated_delivery(self, ship_date: datetime) -> datetime:
        """Calculate estimated delivery date."""

        return ship_date + timedelta(days=self.estimated_delivery_days)

    def get_shipping_label_info(self) -> Dict[str, Any]:
        """Get information for shipping label."""
        return {
            "method": self.method.value if self.method else None,
            "carrier": self.carrier_name,
            "tracking_required": self.tracking_required,
            "hazardous": self.hazardous_materials,
            "packaging": self.packaging_requirements,
        }

    @model_validator(mode="before")
    @classmethod
    def _map_legacy_fields(cls, values: dict) -> dict:
        """Accept legacy keys from older code/tests and map to current model."""
        if not isinstance(values, dict):
            return values

        # Map `incoterms` -> `incoterm`
        if "incoterms" in values and "incoterm" not in values:
            try:
                values["incoterm"] = Incoterms(values.pop("incoterms").lower())
            except Exception:
                # fallback: leave as-is and rely on normal validation to fail if needed
                pass

        # Map `location` -> `carrier_name` if carrier_name not provided
        if "location" in values and "carrier_name" not in values:
            values["carrier_name"] = values.pop("location")

        # Map `insurance_by` to handling_instructions when present
        if "insurance_by" in values and "handling_instructions" not in values:
            values["handling_instructions"] = (
                f"Insurance by: {values.pop('insurance_by')}"
            )

        # Provide a sensible default for estimated_delivery_days
        if "estimated_delivery_days" not in values:
            values.setdefault("estimated_delivery_days", 7)

        return values


class ComplianceStatus(str, Enum):
    """Compliance check status."""

    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"
    WAIVED = "waived"
    EXEMPT = "exempt"


class ComplianceCheck(BaseModel):
    """Compliance check for a purchase order."""

    check_id: UUID = Field(default_factory=uuid4, description="Unique check identifier")
    po_number: str = Field(..., description="Purchase order number")
    check_type: str = Field(..., description="Type of compliance check")
    description: str = Field(..., description="Check description")
    regulation_code: str = Field(..., description="Regulation code or standard")
    status: ComplianceStatus = Field(
        default=ComplianceStatus.PENDING, description="Check status"
    )
    is_required: bool = Field(default=True, description="Whether check is required")
    performed_by: Optional[str] = Field(
        default=None, description="Who performed the check"
    )
    performed_at: Optional[datetime] = Field(
        default=None, description="When check was performed"
    )
    result_details: Optional[str] = Field(default=None, description="Detailed results")
    attachments: List[str] = Field(
        default_factory=list, description="Attachments/documentation"
    )
    next_check_date: Optional[datetime] = Field(
        default=None, description="Next scheduled check"
    )

    model_config = ConfigDict(from_attributes=True)

    def perform_check(
        self, performed_by: str, result: ComplianceStatus, details: Optional[str] = None
    ) -> None:
        """Perform the compliance check."""
        self.performed_by = performed_by
        self.performed_at = datetime.now(UTC)
        self.status = result
        self.result_details = details

        # Set next check date if applicable (e.g., annually)
        if result == ComplianceStatus.PASSED:
            from datetime import timedelta

            self.next_check_date = datetime.now(UTC) + timedelta(
                days=365
            )  # Annual re-check

    def is_compliant(self) -> bool:
        """Check if compliance is satisfied."""
        return self.status in [
            ComplianceStatus.PASSED,
            ComplianceStatus.WAIVED,
            ComplianceStatus.EXEMPT,
        ]

    def get_summary(self) -> Dict[str, Any]:
        """Get compliance check summary."""
        return {
            "check_type": self.check_type,
            "status": self.status.value,
            "performed_at": self.performed_at,
            "is_compliant": self.is_compliant(),
            "regulation": self.regulation_code,
        }


class POCompliancePackage(BaseModel):
    """Complete compliance package for a purchase order."""

    package_id: UUID = Field(
        default_factory=uuid4, description="Unique package identifier"
    )
    po_number: str = Field(..., description="Purchase order number")
    checks: List[ComplianceCheck] = Field(
        default_factory=list, description="List of compliance checks"
    )
    overall_status: ComplianceStatus = Field(
        default=ComplianceStatus.PENDING, description="Overall compliance status"
    )
    reviewed_by: Optional[str] = Field(default=None, description="Reviewer name")
    reviewed_at: Optional[datetime] = Field(default=None, description="Review date")
    valid_until: Optional[datetime] = Field(
        default=None, description="Compliance validity end date"
    )

    model_config = ConfigDict(from_attributes=True)

    def add_check(self, check: ComplianceCheck) -> None:
        """Add a compliance check to the package."""
        self.checks.append(check)
        self._update_overall_status()

    def _update_overall_status(self) -> None:
        """Update overall compliance status based on individual checks."""
        if not self.checks:
            self.overall_status = ComplianceStatus.PENDING
            return

        # Check if any required check failed
        for check in self.checks:
            if check.is_required and check.status == ComplianceStatus.FAILED:
                self.overall_status = ComplianceStatus.FAILED
                return

        # Check if all required checks are passed/waived/exempt
        required_checks = [c for c in self.checks if c.is_required]
        if all(c.is_compliant() for c in required_checks):
            self.overall_status = ComplianceStatus.PASSED
        else:
            self.overall_status = ComplianceStatus.PENDING

    def is_compliant(self) -> bool:
        """Check if entire package is compliant."""
        return self.overall_status in [ComplianceStatus.PASSED, ComplianceStatus.EXEMPT]
