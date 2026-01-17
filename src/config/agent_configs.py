"""
Agent-specific configurations and hyperparameters.
"""

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class AgentType(str, Enum):
    """Types of agents in the system."""

    ORCHESTRATOR = "orchestrator"
    BOM_GENERATOR = "bom_generator"
    INVENTORY_CHECKER = "inventory_checker"
    SUPPLIER_ANALYZER = "supplier_analyzer"
    PO_CREATOR = "po_creator"
    VALIDATOR = "validator"
    RESOURCE_MANAGER = "resource_manager"


class AgentCapability(str, Enum):
    """Agent capabilities."""

    PROMPT_CHAINING = "prompt_chaining"
    PARALLEL_PROCESSING = "parallel_processing"
    ROUTING = "routing"
    EVALUATION = "evaluation"
    OPTIMIZATION = "optimization"
    VALIDATION = "validation"


class AgentMemoryConfig(BaseModel):
    """Agent memory configuration."""

    ENABLED: bool = Field(default=True, description="Enable agent memory")
    MAX_MEMORY_ITEMS: int = Field(default=100, description="Maximum memory items")
    MEMORY_TTL_SECONDS: int = Field(default=3600, description="Memory time-to-live")
    PERSISTENCE_ENABLED: bool = Field(
        default=False, description="Enable memory persistence"
    )


class AgentToolConfig(BaseModel):
    """Agent tool configuration."""

    TOOL_NAME: str = Field(..., description="Tool name")
    ENABLED: bool = Field(default=True, description="Tool enabled")
    TIMEOUT_SECONDS: int = Field(default=30, description="Tool timeout")
    RETRY_ATTEMPTS: int = Field(default=3, description="Retry attempts")


class AgentConfig(BaseModel):
    """Configuration for a single agent."""

    # Allow lower-case aliases (name, persona, description, capabilities,
    # etc.) for compatibility
    model_config = ConfigDict(extra="allow")

    # Basic identification
    AGENT_TYPE: AgentType = Field(..., description="Agent type")
    AGENT_ID: str = Field(..., description="Agent unique identifier")
    AGENT_NAME: str = Field(..., description="Agent display name")
    DESCRIPTION: str = Field(..., description="Agent description")

    # LLM Configuration
    MODEL_NAME: str = Field(default="gpt-4", description="LLM model name")
    TEMPERATURE: float = Field(
        default=0.1, ge=0.0, le=2.0, description="Model temperature"
    )
    MAX_TOKENS: int = Field(
        default=2000, ge=1, le=16000, description="Max tokens per response"
    )
    TOP_P: float = Field(default=1.0, ge=0.0, le=1.0, description="Top-p sampling")
    FREQUENCY_PENALTY: float = Field(
        default=0.0, ge=-2.0, le=2.0, description="Frequency penalty"
    )
    PRESENCE_PENALTY: float = Field(
        default=0.0, ge=-2.0, le=2.0, description="Presence penalty"
    )

    # Performance
    TIMEOUT_SECONDS: int = Field(default=60, description="Agent timeout")
    MAX_RETRIES: int = Field(default=3, description="Maximum retry attempts")
    CONCURRENCY_LIMIT: int = Field(
        default=10, description="Maximum concurrent requests"
    )

    # Capabilities
    CAPABILITIES: List[AgentCapability] = Field(
        default_factory=list, description="Agent capabilities"
    )

    # Memory
    MEMORY: AgentMemoryConfig = Field(default_factory=AgentMemoryConfig)

    # Tools
    TOOLS: List[AgentToolConfig] = Field(
        default_factory=list, description="Available tools"
    )

    # Routing
    ROUTING_PRIORITY: int = Field(
        default=5, ge=1, le=10, description="Routing priority (1-10)"
    )
    HANDLED_TASK_TYPES: List[str] = Field(
        default_factory=list, description="Task types this agent can handle"
    )

    # Monitoring
    ENABLE_METRICS: bool = Field(default=True, description="Enable metrics collection")
    LOG_LEVEL: str = Field(default="INFO", description="Agent log level")

    # Advanced
    SYSTEM_PROMPT: Optional[str] = Field(
        default=None, description="Custom system prompt"
    )
    CUSTOM_PARAMETERS: Dict[str, Any] = Field(
        default_factory=dict, description="Custom parameters"
    )


class OrchestratorConfig(AgentConfig):
    """Specialized configuration for orchestrator agent."""

    def __init__(self, **data):
        super().__init__(**data)
        self.AGENT_TYPE = AgentType.ORCHESTRATOR
        self.CAPABILITIES = [
            AgentCapability.ROUTING,
            AgentCapability.PARALLEL_PROCESSING,
        ]
        self.HANDLED_TASK_TYPES = [
            "supply_chain_request",
            "workflow_orchestration",
            "task_delegation",
        ]

    # Orchestrator specific
    MAX_WORKERS: int = Field(default=10, description="Maximum worker agents")
    TASK_DECOMPOSITION_ENABLED: bool = Field(
        default=True, description="Enable task decomposition"
    )
    DYNAMIC_ROUTING: bool = Field(default=True, description="Enable dynamic routing")
    WORKFLOW_VALIDATION: bool = Field(
        default=True, description="Enable workflow validation"
    )


class BOMGeneratorConfig(AgentConfig):
    """Specialized configuration for BOM generator agent."""

    def __init__(self, **data):
        super().__init__(**data)
        self.AGENT_TYPE = AgentType.BOM_GENERATOR
        self.CAPABILITIES = [AgentCapability.PROMPT_CHAINING]
        self.HANDLED_TASK_TYPES = [
            "bom_generation",
            "component_analysis",
            "material_requirement",
        ]

    # BOM Generator specific
    VALIDATE_BOM: bool = Field(default=True, description="Validate generated BOM")
    INCLUDE_ALTERNATIVES: bool = Field(
        default=True, description="Include alternative components"
    )
    MAX_COMPONENTS: int = Field(default=100, description="Maximum components per BOM")
    STANDARD_COMPLIANCE: List[str] = Field(
        default=["AS9100", "ISO9001"], description="Compliance standards"
    )


class AgentConfigs(BaseModel):
    """Collection of all agent configurations."""

    ORCHESTRATOR: OrchestratorConfig = Field(
        default_factory=lambda: OrchestratorConfig(
            AGENT_TYPE=AgentType.ORCHESTRATOR,
            AGENT_ID="orchestrator_001",
            AGENT_NAME="Supply Chain Orchestrator",
            DESCRIPTION=(
                "Orchestrates supply chain workflows and delegates tasks to "
                "worker agents"
            ),
            MODEL_NAME="gpt-4",
            TEMPERATURE=0.1,
            MAX_TOKENS=4000,
        )
    )

    BOM_GENERATOR: BOMGeneratorConfig = Field(
        default_factory=lambda: BOMGeneratorConfig(
            AGENT_TYPE=AgentType.BOM_GENERATOR,
            AGENT_ID="bom_generator_001",
            AGENT_NAME="BOM Generator Agent",
            DESCRIPTION="Generates Bill of Materials for aerospace turbine components",
            MODEL_NAME="gpt-4",
            TEMPERATURE=0.2,
            MAX_TOKENS=3000,
            MAX_COMPONENTS=50,
        )
    )

    INVENTORY_CHECKER: AgentConfig = Field(
        default_factory=lambda: AgentConfig(
            AGENT_TYPE=AgentType.INVENTORY_CHECKER,
            AGENT_ID="inventory_checker_001",
            AGENT_NAME="Inventory Checker Agent",
            DESCRIPTION="Checks inventory levels and availability of components",
            MODEL_NAME="gpt-4",
            TEMPERATURE=0.1,
            MAX_TOKENS=2000,
            CAPABILITIES=[AgentCapability.PARALLEL_PROCESSING],
            HANDLED_TASK_TYPES=[
                "inventory_check",
                "stock_availability",
                "reorder_point",
            ],
        )
    )

    SUPPLIER_ANALYZER: AgentConfig = Field(
        default_factory=lambda: AgentConfig(
            AGENT_TYPE=AgentType.SUPPLIER_ANALYZER,
            AGENT_ID="supplier_analyzer_001",
            AGENT_NAME="Supplier Analyzer Agent",
            DESCRIPTION="Analyzes and evaluates suppliers based on multiple criteria",
            MODEL_NAME="gpt-4",
            TEMPERATURE=0.1,
            MAX_TOKENS=2500,
            CAPABILITIES=[AgentCapability.EVALUATION, AgentCapability.OPTIMIZATION],
            HANDLED_TASK_TYPES=[
                "supplier_evaluation",
                "risk_assessment",
                "performance_analysis",
                "compliance_check",
            ],
        )
    )

    PO_CREATOR: AgentConfig = Field(
        default_factory=lambda: AgentConfig(
            AGENT_TYPE=AgentType.PO_CREATOR,
            AGENT_ID="po_creator_001",
            AGENT_NAME="Purchase Order Creator Agent",
            DESCRIPTION="Creates and validates purchase orders based on requirements",
            MODEL_NAME="gpt-4",
            TEMPERATURE=0.1,
            MAX_TOKENS=3000,
            CAPABILITIES=[AgentCapability.VALIDATION],
            HANDLED_TASK_TYPES=[
                "purchase_order_creation",
                "po_validation",
                "vendor_selection",
                "contract_generation",
            ],
        )
    )

    VALIDATOR: AgentConfig = Field(
        default_factory=lambda: AgentConfig(
            AGENT_TYPE=AgentType.VALIDATOR,
            AGENT_ID="validator_001",
            AGENT_NAME="Quality Validator Agent",
            DESCRIPTION="Validates outputs and ensures quality standards",
            MODEL_NAME="gpt-4",
            TEMPERATURE=0.1,
            MAX_TOKENS=2000,
            CAPABILITIES=[AgentCapability.VALIDATION, AgentCapability.EVALUATION],
            HANDLED_TASK_TYPES=[
                "quality_check",
                "compliance_validation",
                "data_validation",
                "output_verification",
            ],
        )
    )

    RESOURCE_MANAGER: AgentConfig = Field(
        default_factory=lambda: AgentConfig(
            AGENT_TYPE=AgentType.RESOURCE_MANAGER,
            AGENT_ID="resource_manager_001",
            AGENT_NAME="Resource Manager Agent",
            DESCRIPTION="Manages and validates resources and test runs",
            MODEL_NAME="gpt-4",
            TEMPERATURE=0.1,
            MAX_TOKENS=2000,
            CAPABILITIES=[AgentCapability.VALIDATION],
            HANDLED_TASK_TYPES=[
                "resource_validation",
                "test_run_management",
                "capacity_planning",
                "resource_allocation",
            ],
        )
    )

    def get_agent_config(self, agent_type: AgentType) -> Optional[AgentConfig]:
        """Get configuration for specific agent type."""
        agent_map = {
            AgentType.ORCHESTRATOR: self.ORCHESTRATOR,
            AgentType.BOM_GENERATOR: self.BOM_GENERATOR,
            AgentType.INVENTORY_CHECKER: self.INVENTORY_CHECKER,
            AgentType.SUPPLIER_ANALYZER: self.SUPPLIER_ANALYZER,
            AgentType.PO_CREATOR: self.PO_CREATOR,
            AgentType.VALIDATOR: self.VALIDATOR,
            AgentType.RESOURCE_MANAGER: self.RESOURCE_MANAGER,
        }
        return agent_map.get(agent_type)

    def get_all_configs(self) -> List[AgentConfig]:
        """Get all agent configurations."""
        return [
            self.ORCHESTRATOR,
            self.BOM_GENERATOR,
            self.INVENTORY_CHECKER,
            self.SUPPLIER_ANALYZER,
            self.PO_CREATOR,
            self.VALIDATOR,
            self.RESOURCE_MANAGER,
        ]


# Default configurations
DEFAULT_AGENT_CONFIGS = AgentConfigs()
