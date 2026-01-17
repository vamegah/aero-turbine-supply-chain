"""
Bill of Materials data structures for aerospace turbine components.
"""

from datetime import UTC, datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import ConfigDict, Field, field_validator

from .schemas import AuditMixin, BaseModel, MaterialCategory, QualityGrade


class ComponentType(str, Enum):
    """Types of components in aerospace turbines."""

    BLADE = "blade"
    DISC = "disc"
    SHAFT = "shaft"
    CASING = "casing"
    BEARING = "bearing"
    SEAL = "seal"
    FASTENER = "fastener"
    ELECTRONIC = "electronic"
    HYDRAULIC = "hydraulic"
    PNEUMATIC = "pneumatic"


class MaterialType(str, Enum):
    """Types of materials used in aerospace manufacturing."""

    COMPOSITE = "composite"
    TITANIUM_ALLOY = "titanium_alloy"
    NICKEL_SUPERALLOY = "nickel_superalloy"
    ALUMINUM_ALLOY = "aluminum_alloy"
    STEEL = "steel"
    CERAMIC = "ceramic"
    POLYMER = "polymer"
    OTHER = "other"


class CertificationStandard(str, Enum):
    """Industry certification standards."""

    AS9100 = "AS9100"
    NADCAP = "NADCAP"
    ISO9001 = "ISO9001"
    FAA_PMA = "FAA_PMA"
    EASA = "EASA"
    MILSPEC = "MILSPEC"
    CUSTOM = "custom"


class HeatTreatment(str, Enum):
    """Types of heat treatments."""

    SOLUTION_TREATED = "solution_treated"
    AGED = "aged"
    ANNEALED = "annealed"
    QUENCHED = "quenched"
    TEMPERED = "tempered"
    STRESS_RELIEVED = "stress_relieved"
    NONE = "none"


class SurfaceFinish(str, Enum):
    """Types of surface finishes."""

    ANODIZED = "anodized"
    ALODINED = "alodined"
    CADMIUM_PLATED = "cadmium_plated"
    ELECTROPOLISHED = "electropolished"
    PASSIVATED = "passivated"
    SHOT_PEENED = "shot_peened"
    AS_MACHINED = "as_machined"
    PAINTED = "painted"


class MaterialSpecification(BaseModel):
    """
    Comprehensive material specification for aerospace components.
    Includes material properties, certifications, treatments, and manufacturing requirements.
    """

    model_config = ConfigDict(from_attributes=True)

    # Basic Identification
    specification_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for this material specification",
    )
    material_type: MaterialType = Field(
        ..., description="Type of material (composite, titanium alloy, etc.)"
    )
    material_grade: str = Field(
        ...,
        description="Material grade designation (e.g., Ti-6Al-4V, Inconel 718, 7075-T6)",
    )
    common_name: Optional[str] = Field(
        default=None, description="Common name for the material"
    )

    # Manufacturing and Processing
    heat_treatment: HeatTreatment = Field(
        default=HeatTreatment.NONE, description="Required heat treatment process"
    )
    surface_finish: SurfaceFinish = Field(
        default=SurfaceFinish.AS_MACHINED, description="Required surface finish"
    )
    special_processes: List[str] = Field(
        default_factory=list, description="Special manufacturing processes required"
    )

    # Mechanical Properties (typical values)
    tensile_strength_min_mpa: Optional[float] = Field(
        default=None, ge=0, description="Minimum tensile strength in MPa"
    )
    yield_strength_min_mpa: Optional[float] = Field(
        default=None, ge=0, description="Minimum yield strength in MPa"
    )
    elongation_min_percent: Optional[float] = Field(
        default=None, ge=0, le=100, description="Minimum elongation percentage"
    )
    hardness: Optional[str] = Field(
        default=None,
        description="Hardness specification (e.g., HRC 35-40, Brinell 300)",
    )
    density_g_per_cm3: Optional[float] = Field(
        default=None, ge=0, description="Material density in g/cm³"
    )

    # Thermal Properties
    max_service_temp_c: Optional[float] = Field(
        default=None, description="Maximum service temperature in Celsius"
    )
    min_service_temp_c: Optional[float] = Field(
        default=None, description="Minimum service temperature in Celsius"
    )
    thermal_conductivity: Optional[float] = Field(
        default=None, ge=0, description="Thermal conductivity W/m·K"
    )

    # Chemical Composition (key elements for alloys)
    chemical_composition: Dict[str, float] = Field(
        default_factory=dict,
        description="Key chemical composition elements and percentages",
    )

    # Certification and Compliance
    certification_standards: List[CertificationStandard] = Field(
        default_factory=list, description="Required certification standards"
    )
    material_certification_required: bool = Field(
        default=True, description="Whether material certification (C of C) is required"
    )
    traceability_required: bool = Field(
        default=True,
        description="Whether full traceability to melt/heat lot is required",
    )

    # Standards and Specifications
    ams_spec: Optional[str] = Field(
        default=None, description="Aerospace Material Specification (AMS) number"
    )
    astm_spec: Optional[str] = Field(default=None, description="ASTM specification")
    mil_spec: Optional[str] = Field(default=None, description="Military specification")
    internal_spec: Optional[str] = Field(
        default=None, description="Internal company specification"
    )

    # Quality and Testing
    ndt_requirements: List[str] = Field(
        default_factory=list, description="Non-destructive testing requirements"
    )
    destructive_testing_required: bool = Field(
        default=False, description="Whether destructive testing is required"
    )
    sample_testing_frequency: Optional[str] = Field(
        default=None,
        description="Frequency of sample testing (e.g., per heat lot, per shipment)",
    )

    # Manufacturing Constraints
    max_thickness_mm: Optional[float] = Field(
        default=None, gt=0, description="Maximum available thickness in mm"
    )
    available_forms: List[str] = Field(
        default_factory=lambda: ["plate", "bar", "sheet"],
        description="Available material forms (plate, bar, sheet, billet, etc.)",
    )
    lead_time_days: int = Field(
        default=30, ge=0, description="Typical lead time in days"
    )

    # Safety and Handling
    special_handling_required: bool = Field(
        default=False, description="Whether special handling is required"
    )
    safety_notes: Optional[str] = Field(
        default=None, description="Safety precautions for handling and processing"
    )

    # Metadata
    revision: str = Field(
        default="A", description="Revision letter of the specification"
    )
    effective_date: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Date when specification becomes effective",
    )
    superseded_by: Optional[UUID] = Field(
        default=None, description="ID of specification that supersedes this one"
    )
    notes: Optional[str] = Field(
        default=None, description="Additional notes or special requirements"
    )

    @field_validator("chemical_composition")
    @classmethod
    def validate_chemical_composition(cls, v: Dict[str, float]) -> Dict[str, float]:
        """Validate chemical composition percentages sum to reasonable values."""
        if v:
            total = sum(v.values())
            # Allow for trace elements, but warn if total is too high
            if total > 105:  # Allow for some rounding and trace elements
                msg = (
                    f"Chemical composition percentages sum to {total}%, "
                    "which is too high"
                )
                raise ValueError(msg)
        return v

    @field_validator("material_grade")
    @classmethod
    def validate_material_grade(cls, v: str) -> str:
        """Validate material grade format."""
        v = v.strip()
        if not v:
            raise ValueError("Material grade cannot be empty")
        return v.upper()

    @field_validator("ams_spec", "astm_spec", "mil_spec")
    @classmethod
    def validate_spec_format(cls, v: Optional[str]) -> Optional[str]:
        """Validate specification format."""
        if v is None:
            return v
        v = v.strip().upper()
        if not v:
            return None
        return v

    def get_key_properties(self) -> Dict[str, Any]:
        """Get key mechanical and physical properties."""
        return {
            "material_type": self.material_type.value,
            "material_grade": self.material_grade,
            "tensile_strength_mpa": self.tensile_strength_min_mpa,
            "yield_strength_mpa": self.yield_strength_min_mpa,
            "density_g_per_cm3": self.density_g_per_cm3,
            "max_service_temp_c": self.max_service_temp_c,
            "certification_standards": [s.value for s in self.certification_standards],
            "available_forms": self.available_forms,
        }

    def is_certified_for_standard(self, standard: CertificationStandard) -> bool:
        """Check if material is certified for a specific standard."""
        return standard in self.certification_standards

    def is_suitable_for_temperature(self, temperature_c: float) -> bool:
        """Check if material is suitable for given temperature."""
        if self.max_service_temp_c is None:
            return True  # No temperature limit specified
        return temperature_c <= self.max_service_temp_c

    def get_lead_time_category(self) -> str:
        """Categorize lead time."""
        if self.lead_time_days <= 7:
            return "express"
        elif self.lead_time_days <= 14:
            return "standard"
        elif self.lead_time_days <= 30:
            return "normal"
        else:
            return "extended"

    def to_summary_dict(self) -> Dict[str, Any]:
        """Convert to summary dictionary for quick reference."""
        return {
            "specification_id": str(self.specification_id),
            "material_type": self.material_type.value,
            "material_grade": self.material_grade,
            "common_name": self.common_name,
            "heat_treatment": self.heat_treatment.value,
            "surface_finish": self.surface_finish.value,
            "key_properties": self.get_key_properties(),
            "lead_time_days": self.lead_time_days,
            "lead_time_category": self.get_lead_time_category(),
        }

    def __str__(self) -> str:
        """String representation."""
        return f"{self.material_grade} ({self.material_type.value})"

    def __repr__(self) -> str:
        """Detailed representation."""
        return (
            f"MaterialSpecification(id={self.specification_id}, "
            f"grade={self.material_grade}, type={self.material_type.value})"
        )


class BOMComponent(AuditMixin):
    """Individual component in a Bill of Materials."""

    id: str = Field(default_factory=lambda: f"COMP_{uuid4().hex[:8].upper()}")
    part_number: str = Field(..., description="Manufacturer part number")
    description: str = Field(..., description="Component description")
    component_type: ComponentType = Field(..., description="Type of component")
    material_category: MaterialCategory = Field(..., description="Material category")
    quality_grade: QualityGrade = Field(default=QualityGrade.AEROSPACE)
    quantity: int = Field(..., ge=1, description="Required quantity")
    unit_of_measure: str = Field(default="EA", description="Unit of measurement")
    unit_price: Decimal = Field(
        default=Decimal("0.00"), ge=0, description="Price per unit"
    )
    specifications: Dict[str, Any] = Field(
        default_factory=dict, description="Technical specifications"
    )
    lead_time_days: int = Field(default=30, ge=0, description="Lead time in days")
    criticality: int = Field(default=1, ge=1, le=5, description="Criticality level 1-5")
    alternative_part_numbers: List[str] = Field(default_factory=list)
    notes: Optional[str] = None

    @property
    def total_cost(self) -> Decimal:
        """Calculate total cost for this component."""
        return self.unit_price * Decimal(str(self.quantity))


class BOMRequirements(BaseModel):
    """Requirements for generating a BOM."""

    product_name: str = Field(..., description="Name of the product")
    product_code: str = Field(..., description="Product code/SKU")
    turbine_model: str = Field(..., description="Turbine model number")
    quantity: int = Field(default=1, ge=1, description="Quantity to produce")
    specifications: Dict[str, Any] = Field(
        default_factory=dict, description="Product specifications"
    )
    quality_standards: List[str] = Field(
        default_factory=lambda: ["AS9100", "ISO9001"],
        description="Required quality standards",
    )
    target_cost: Optional[Decimal] = Field(None, description="Target cost per unit")
    delivery_date: Optional[str] = Field(None, description="Required delivery date")
    special_requirements: Optional[str] = None


class BOM(AuditMixin):
    """Complete Bill of Materials."""

    id: str = Field(default_factory=lambda: f"BOM_{uuid4().hex[:8].upper()}")
    bom_number: str = Field(..., description="BOM reference number")
    product_name: str = Field(..., description="Product name")
    product_code: str = Field(..., description="Product code")
    version: str = Field(default="1.0", description="BOM version")
    revision: str = Field(default="A", description="Revision letter")

    # Components
    components: List[BOMComponent] = Field(default_factory=list)

    # Metadata
    status: str = Field(default="draft")
    approval_status: str = Field(default="pending")
    estimated_total_cost: Decimal = Field(default=Decimal("0.00"))
    created_by_engineer: str = Field(default="system")
    approved_by: Optional[str] = None
    approval_date: Optional[str] = None

    # Relationships
    parent_bom_id: Optional[str] = None
    related_project: Optional[str] = None

    @property
    def component_count(self) -> int:
        """Get total number of components."""
        return len(self.components)

    @property
    def total_components_quantity(self) -> int:
        """Get total quantity of all components."""
        return sum(comp.quantity for comp in self.components)

    def calculate_total_cost(self) -> Decimal:
        """Calculate total estimated cost."""
        total = Decimal("0.00")
        for component in self.components:
            total += component.total_cost
        self.estimated_total_cost = total
        return total

    def get_components_by_type(
        self, component_type: ComponentType
    ) -> List[BOMComponent]:
        """Get components filtered by type."""
        return [
            comp for comp in self.components if comp.component_type == component_type
        ]

    def get_critical_components(self, threshold: int = 3) -> List[BOMComponent]:
        """Get components with criticality above threshold."""
        return [comp for comp in self.components if comp.criticality >= threshold]

    def validate(self) -> List[str]:
        """Validate BOM and return list of issues."""
        issues = []

        if not self.components:
            issues.append("BOM has no components")

        for idx, component in enumerate(self.components):
            if component.quantity <= 0:
                issues.append(f"Component {idx+1}: Quantity must be positive")
            if component.unit_price < 0:
                issues.append(f"Component {idx+1}: Unit price cannot be negative")
            if not component.part_number:
                issues.append(f"Component {idx+1}: Part number is required")

        return issues


class ValidationSeverity(str, Enum):
    """Severity levels for validation issues."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class BOMComponentStatus(str, Enum):
    """Status of BOM components."""

    AVAILABLE = "available"
    PARTIAL_AVAILABLE = "partial_available"
    NOT_AVAILABLE = "not_available"
    NEEDS_ALTERNATIVE = "needs_alternative"
    DISCONTINUED = "discontinued"


class ValidationIssue(BaseModel):
    """Individual validation issue/error."""

    model_config = ConfigDict(from_attributes=True)

    issue_id: UUID = Field(default_factory=uuid4, description="Unique issue identifier")
    component_part_number: Optional[str] = Field(
        default=None, description="Affected component part number"
    )
    severity: ValidationSeverity = Field(..., description="Issue severity")
    category: str = Field(..., description="Issue category")
    description: str = Field(..., description="Detailed description")
    recommendation: Optional[str] = Field(
        default=None, description="Recommended action"
    )
    source: str = Field(..., description="Source of validation (agent, rule, etc.)")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="When issue was detected"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    @field_validator("severity")
    @classmethod
    def validate_severity(cls, v):
        """Ensure severity is a valid ValidationSeverity value."""
        # Accept enum instances directly
        if isinstance(v, ValidationSeverity):
            return v
        # Allow string values and convert to enum
        if isinstance(v, str):
            try:
                return ValidationSeverity(v)
            except ValueError:
                valid = [e.value for e in ValidationSeverity]
                raise ValueError(f"Invalid severity: {v}. Must be one of {valid}")
        raise ValueError("Invalid severity type")


class ComponentAvailability(BaseModel):
    """Availability information for a single component."""

    model_config = ConfigDict(from_attributes=True)

    part_number: str = Field(..., description="Component part number")
    required_quantity: float = Field(..., gt=0, description="Quantity required")
    available_quantity: int = Field(
        ..., ge=0, description="Quantity available in inventory"
    )
    status: BOMComponentStatus = Field(..., description="Availability status")
    lead_time_days: int = Field(..., ge=0, description="Lead time if not available")
    alternative_part_numbers: List[str] = Field(
        default_factory=list, description="Alternative part numbers"
    )
    warehouses: List[str] = Field(
        default_factory=list, description="Warehouses where available"
    )
    unit_cost: float = Field(..., ge=0, description="Cost per unit")
    total_cost: float = Field(
        default=0.0, ge=0, description="Total cost for required quantity"
    )

    @field_validator("total_cost")
    @classmethod
    def calculate_total_cost(cls, v: float, values) -> float:
        """Calculate total cost if not provided (0)."""
        if v == 0 and "required_quantity" in values.data and "unit_cost" in values.data:
            return values.data["required_quantity"] * values.data["unit_cost"]
        return v

    def is_immediately_available(self) -> bool:
        """Check if component is immediately available."""
        return self.status == BOMComponentStatus.AVAILABLE

    def get_availability_percentage(self) -> float:
        """Get percentage of required quantity available."""
        if self.required_quantity <= 0:
            return 100.0
        return (self.available_quantity / self.required_quantity) * 100


class BOValidationResult(BaseModel):
    """Result of BOM validation process."""

    model_config = ConfigDict(from_attributes=True)

    # Identification
    validation_id: UUID = Field(
        default_factory=uuid4, description="Unique validation identifier"
    )
    bom_id: Optional[UUID] = Field(default=None, description="BOM being validated")
    product_name: str = Field(..., description="Product being validated")

    # Validation Status
    is_valid: bool = Field(..., description="Overall validation status")
    validation_score: float = Field(
        ..., ge=0, le=100, description="Validation score (0-100)"
    )
    validated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Validation timestamp"
    )

    # Component Analysis
    total_components: int = Field(..., description="Total components in BOM")
    components_available: int = Field(
        ..., ge=0, description="Number of fully available components"
    )
    components_partial: int = Field(
        ..., ge=0, description="Number of partially available components"
    )
    components_unavailable: int = Field(
        ..., ge=0, description="Number of unavailable components"
    )

    # Financial Metrics
    total_estimated_cost: float = Field(..., ge=0, description="Total estimated cost")
    lead_time_days: int = Field(
        ..., ge=0, description="Maximum lead time for all components"
    )
    critical_path_items: List[str] = Field(
        default_factory=list, description="Critical path items"
    )

    # Issues & Recommendations
    issues: List[ValidationIssue] = Field(
        default_factory=list, description="Validation issues found"
    )
    recommendations: List[str] = Field(
        default_factory=list, description="Recommendations for improvement"
    )

    # Component Details
    component_availability: List[ComponentAvailability] = Field(
        default_factory=list, description="Availability details for each component"
    )

    # Metadata
    validated_by: str = Field(
        default="system", description="Who/what performed validation"
    )
    validation_rule_version: str = Field(
        default="1.0", description="Validation rules version"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    @field_validator("validation_score")
    @classmethod
    def validate_score_consistency(cls, v: float, values) -> float:
        """Ensure validation score is consistent with is_valid flag."""
        if "is_valid" in values.data:
            is_valid = values.data["is_valid"]
            # If is_valid is True, score should be >= 80 (configurable threshold)
            if is_valid and v < 80:
                raise ValueError(f"Validation score {v} is too low for valid BOM")
            # If is_valid is False, score should be < 80
            elif not is_valid and v >= 80:
                raise ValueError(f"Validation score {v} is too high for invalid BOM")
        return v

    @field_validator(
        "components_available", "components_partial", "components_unavailable"
    )
    @classmethod
    def validate_component_counts(cls, v: int, info) -> int:
        """Validate component counts consistency."""
        if "total_components" in info.data:
            total = info.data["total_components"]
            # Check that sum doesn't exceed total
            values = info.data
            available = values.get("components_available", 0)
            partial = values.get("components_partial", 0)
            unavailable = values.get("components_unavailable", 0)

            if available + partial + unavailable > total:
                raise ValueError(
                    (
                        f"Component counts exceed total ("
                        f"{available}+{partial}+{unavailable} > {total})"
                    )
                )
        return v

    def add_issue(
        self,
        severity: ValidationSeverity,
        category: str,
        description: str,
        component_part_number: Optional[str] = None,
        recommendation: Optional[str] = None,
        source: str = "system",
    ) -> None:
        """Add a validation issue."""
        issue = ValidationIssue(
            severity=severity,
            category=category,
            description=description,
            component_part_number=component_part_number,
            recommendation=recommendation,
            source=source,
        )
        self.issues.append(issue)

        # Update validation status based on issue severity
        if severity in [ValidationSeverity.CRITICAL, ValidationSeverity.HIGH]:
            self.is_valid = False
            self.validation_score = max(0, self.validation_score - 20)
        elif severity == ValidationSeverity.MEDIUM:
            self.validation_score = max(0, self.validation_score - 10)
        elif severity == ValidationSeverity.LOW:
            self.validation_score = max(0, self.validation_score - 5)

    def add_component_availability(self, component: ComponentAvailability) -> None:
        """Add component availability information."""
        self.component_availability.append(component)

        # Update counts based on component status
        if component.status == BOMComponentStatus.AVAILABLE:
            self.components_available += 1
        elif component.status == BOMComponentStatus.PARTIAL_AVAILABLE:
            self.components_partial += 1
        elif component.status in [
            BOMComponentStatus.NOT_AVAILABLE,
            BOMComponentStatus.NEEDS_ALTERNATIVE,
            BOMComponentStatus.DISCONTINUED,
        ]:
            self.components_unavailable += 1

        # Update total cost
        self.total_estimated_cost += component.total_cost

        # Update lead time if this component has longer lead time
        if component.lead_time_days > self.lead_time_days:
            self.lead_time_days = component.lead_time_days
            if component.status != BOMComponentStatus.AVAILABLE:
                self.critical_path_items.append(component.part_number)

    def calculate_validation_score(self) -> float:
        """Calculate and update validation score based on current data."""
        base_score = 100.0

        # Deduct for unavailable components
        if self.total_components > 0:
            unavailable_ratio = self.components_unavailable / self.total_components
            base_score -= unavailable_ratio * 50  # Up to 50 points deduction

            partial_ratio = self.components_partial / self.total_components
            base_score -= partial_ratio * 25  # Up to 25 points deduction

        # Deduct for issues
        for issue in self.issues:
            if issue.severity == ValidationSeverity.CRITICAL:
                base_score -= 20
            elif issue.severity == ValidationSeverity.HIGH:
                base_score -= 15
            elif issue.severity == ValidationSeverity.MEDIUM:
                base_score -= 10
            elif issue.severity == ValidationSeverity.LOW:
                base_score -= 5

        # Ensure score is in range
        base_score = max(0, min(100, base_score))

        # Update is_valid based on score
        self.is_valid = base_score >= 80
        self.validation_score = base_score

        return base_score

    def get_issue_summary(self) -> Dict[str, int]:
        """Get summary of issues by severity."""
        summary = {severity.value: 0 for severity in ValidationSeverity}
        for issue in self.issues:
            summary[issue.severity.value] += 1
        return summary

    def get_availability_summary(self) -> Dict[str, float]:
        """Get summary of component availability."""
        if not self.component_availability:
            return {}

        total_required = sum(c.required_quantity for c in self.component_availability)
        total_available = sum(c.available_quantity for c in self.component_availability)

        return {
            "total_required_quantity": total_required,
            "total_available_quantity": total_available,
            "availability_percentage": (
                (total_available / total_required * 100) if total_required > 0 else 0
            ),
            "fully_available_components": self.components_available,
            "partially_available_components": self.components_partial,
            "unavailable_components": self.components_unavailable,
        }

    def to_dict(self) -> Dict[str, Any]:
        """Convert validation result to dictionary."""
        return self.model_dump()

    @classmethod
    def create_empty(
        cls, product_name: str, total_components: int = 0
    ) -> "BOValidationResult":
        """Create an empty validation result."""
        return cls(
            product_name=product_name,
            is_valid=False,
            validation_score=0,
            total_components=total_components,
            components_available=0,
            components_partial=0,
            components_unavailable=0,
            total_estimated_cost=0,
            lead_time_days=0,
        )
