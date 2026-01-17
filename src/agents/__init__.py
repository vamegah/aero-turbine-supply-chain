# src/agents/__init__.py
"""
AeroTurbine Solutions - Multi-Agent Supply Chain System
"""

from .base_agent import AgentConfig, BaseAgent, create_agent
from .bom_generator_agent import BOMGeneratorAgent
from .inventory_agent import InventoryAgent
from .orchestrator_agent import OrchestratorAgent
from .po_creator_agent import POCreatorAgent
from .resource_manager_agent import ResourceManagerAgent
from .supplier_analyzer_agent import SupplierAnalyzerAgent
from .validator_agent import ValidatorAgent

__all__ = [
    "BaseAgent",
    "AgentConfig",
    "create_agent",
    "OrchestratorAgent",
    "BOMGeneratorAgent",
    "InventoryAgent",
    "SupplierAnalyzerAgent",
    "POCreatorAgent",
    "ValidatorAgent",
    "ResourceManagerAgent",
    "AgentType",
    "WorkflowStatus",
    "PriorityLevel",
]

# Agent configurations for quick setup
AGENT_CONFIGS = {
    "orchestrator": AgentConfig(
        name="Supply Chain Orchestrator",
        persona="Expert supply chain coordinator with deep knowledge of aerospace manufacturing processes",
        description="Coordinates all supply chain activities and delegates tasks to specialized agents",
        capabilities=[
            "Workflow orchestration",
            "Task delegation",
            "Resource allocation",
            "Conflict resolution",
            "Progress monitoring",
        ],
        temperature=0.3,
        max_tokens=4000,
    ),
    "bom_generator": AgentConfig(
        name="BOM Generator",
        persona="Senior aerospace engineer with expertise in turbine component design and manufacturing",
        description="Generates and validates Bills of Materials for turbine components",
        capabilities=[
            "BOM creation from specifications",
            "Component standardization",
            "Material requirement analysis",
            "Manufacturing process mapping",
        ],
        temperature=0.1,
        max_tokens=3000,
    ),
    "inventory": AgentConfig(
        name="Inventory Manager",
        persona="Inventory optimization specialist with aerospace supply chain experience",
        description="Manages and optimizes inventory levels across warehouses",
        capabilities=[
            "Real-time inventory tracking",
            "Stock level optimization",
            "Reorder point calculation",
            "Inventory forecasting",
        ],
        temperature=0.2,
        max_tokens=2500,
    ),
    "supplier_analyzer": AgentConfig(
        name="Supplier Analyst",
        persona="Procurement specialist with deep knowledge of aerospace supplier ecosystem",
        description="Analyzes and evaluates suppliers based on multiple criteria",
        capabilities=[
            "Supplier performance evaluation",
            "Risk assessment",
            "Cost analysis",
            "Compliance verification",
        ],
        temperature=0.2,
        max_tokens=3500,
    ),
    "po_creator": AgentConfig(
        name="Purchase Order Creator",
        persona="Precision-focused procurement officer with expertise in aerospace regulations",
        description="Creates and validates purchase orders for turbine components",
        capabilities=[
            "Purchase order generation",
            "Regulatory compliance checking",
            "Document validation",
            "Approval workflow management",
        ],
        temperature=0.1,
        max_tokens=2800,
    ),
    "validator": AgentConfig(
        name="Quality Validator",
        persona="Meticulous quality assurance engineer with aerospace certification",
        description="Validates all outputs against quality standards and business rules",
        capabilities=[
            "Quality assurance",
            "Compliance verification",
            "Error detection",
            "Standards enforcement",
        ],
        temperature=0.1,
        max_tokens=2000,
    ),
    "resource_manager": AgentConfig(
        name="Resource Manager",
        persona="Resource optimization specialist with manufacturing background",
        description="Manages and validates resources against test runs and constraints",
        capabilities=[
            "Resource allocation",
            "Constraint validation",
            "Capacity planning",
            "Optimization modeling",
        ],
        temperature=0.2,
        max_tokens=3000,
    ),
}
