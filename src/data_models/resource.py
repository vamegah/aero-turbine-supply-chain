from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Resource:
    id: str
    name: str
    type: Any
    quantity: int
    cost_per_unit: float
    quality_grade: str
    unit: str = "pcs"
    constraints: List[Any] = field(default_factory=list)
    lead_time_days: int = 0
    certifications: List[str] = field(default_factory=list)


@dataclass
class ResourceRequirement:
    resource_id: str
    quantity: int
    duration_hours: int
    start_time: Optional[str] = None
    priority: str = "normal"
    constraints: List[Any] = field(default_factory=list)


@dataclass
class ResourceAllocation:
    resource_id: str
    quantity: int
    status: str = "allocated"
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Optional legacy fields used by agent code/tests
    project_id: Optional[str] = None
    resource_name: Optional[str] = None
    allocation_date: Optional[str] = None
    duration_hours: Optional[float] = None
    start_time: Optional[str] = None
    priority: Optional[str] = None
    cost: Optional[float] = None
    constraints: List[Any] = field(default_factory=list)
