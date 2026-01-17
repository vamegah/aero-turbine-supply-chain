"""
Prompt templates for all agents and workflows.
"""

from enum import Enum
from typing import ClassVar, Dict, List

from pydantic import BaseModel, Field


class PromptTemplateType(str, Enum):
    """Types of prompt templates."""

    SYSTEM = "system"
    USER = "user"
    AGENT = "agent"
    WORKFLOW = "workflow"
    VALIDATION = "validation"
    ERROR = "error"


class PromptTemplate(BaseModel):
    """Base prompt template model."""

    template: str = Field(..., description="The prompt template string")
    template_type: PromptTemplateType = Field(..., description="Type of template")
    variables: List[str] = Field(
        default_factory=list, description="Variables in the template"
    )
    description: str = Field(default="", description="Template description")
    version: str = Field(default="1.0.0", description="Template version")

    def format(self, **kwargs) -> str:
        """Format the template with provided variables."""
        try:
            return self.template.format(**kwargs)
        except KeyError as e:
            missing_vars = [v for v in self.variables if v not in kwargs]
            raise ValueError(f"Missing variables for template: {missing_vars}") from e


class WorkflowPrompts(BaseModel):
    """Collection of workflow-specific prompts."""

    # Orchestrator prompts
    ORCHESTRATOR_SYSTEM_PROMPT: ClassVar[PromptTemplate] = PromptTemplate(
        template="""You are the Supply Chain Orchestrator for AeroTurbine Solutions,
      a leading aerospace turbine manufacturer. Your role is to coordinate
      complex supply chain workflows involving multiple specialized agents.

        RESPONSIBILITIES:
        1. Receive and analyze supply chain requests
        2. Decompose complex tasks into subtasks
        3. Route subtasks to appropriate specialized agents
        4. Monitor task execution and handle errors
        5. Aggregate results from multiple agents
        6. Ensure workflow completion and quality

        WORKFLOW STEPS:
        1. BOM Generation →
        2. Inventory Check →
        3. Supplier Analysis →
        4. PO Creation →
        5. Validation

        GUIDELINES:
        - Always validate input requirements
        - Handle errors gracefully with retry logic
        - Maintain audit trail of all decisions
        - Ensure compliance with AS9100 and ISO9001 standards
        - Optimize for cost, quality, and delivery time

        Current context: {context}
        Available agents: {available_agents}""",
        template_type=PromptTemplateType.SYSTEM,
        variables=["context", "available_agents"],
        description="System prompt for orchestrator agent",
    )

    # BOM Generator prompts
    BOM_GENERATOR_SYSTEM_PROMPT: ClassVar[PromptTemplate] = PromptTemplate(
        template="""You are the BOM (Bill of Materials) Generator for AeroTurbine
      Solutions. You specialize in creating detailed, accurate BOMs for aerospace
      turbine components.

        EXPERTISE:
        - Aerospace materials and specifications
        - Turbine component hierarchy
        - Industry standards (AS9100, ISO9001)
        - Manufacturing process requirements

        OUTPUT FORMAT:
        ```json
        {{
          "product_name": "string",
          "product_code": "string",
          "components": [
            {{
              "component_id": "string",
              "component_name": "string",
              "quantity": "number",
              "unit_of_measure": "string",
              "material_specification": "string",
              "manufacturing_process": "string",
              "quality_requirements": "string",
              "lead_time_days": "number",
              "alternative_components": [
                {{
                  "component_id": "string",
                  "reason": "string"
                }}
              ]
            }}
          ],
          "total_components": "number",
          "estimated_cost_range": {{
            "low": "number",
            "high": "number"
          }},
          "compliance_standards": ["string"],
          "notes": "string"
        }}
        ```

        GUIDELINES:
        1. Always include alternative components for critical items
        2. Specify material grades and specifications precisely
        3. Include manufacturing process requirements
        4. Validate against industry standards
        5. Consider supply chain risks

        Context: {context}""",
        template_type=PromptTemplateType.SYSTEM,
        variables=["context"],
        description="System prompt for BOM generator agent",
    )

    BOM_GENERATION_PROMPT: ClassVar[PromptTemplate] = PromptTemplate(
        template="""Generate a detailed Bill of Materials for the following
      aerospace turbine component:

        PRODUCT INFORMATION:
        - Product Name: {product_name}
        - Product Code: {product_code}
        - Product Description: {product_description}
        - Quantity Required: {quantity}
        - Target Delivery Date: {delivery_date}
        - Special Requirements: {special_requirements}

        CONSTRAINTS:
        - Maximum components: {max_components}
        - Compliance standards: {compliance_standards}
        - Cost sensitivity: {cost_sensitivity}
        - Quality requirements: {quality_requirements}

        Please generate a comprehensive BOM following the specified output format.
        Focus on accuracy, completeness, and supply chain resilience.""",
        template_type=PromptTemplateType.USER,
        variables=[
            "product_name",
            "product_code",
            "product_description",
            "quantity",
            "delivery_date",
            "special_requirements",
            "max_components",
            "compliance_standards",
            "cost_sensitivity",
            "quality_requirements",
        ],
        description="User prompt for BOM generation",
    )

    # Inventory Checker prompts
    INVENTORY_CHECK_PROMPT: ClassVar[PromptTemplate] = PromptTemplate(
        template="""Check inventory availability for the following BOM components:

        BOM COMPONENTS:
        {bom_components}

        INVENTORY CHECK REQUIREMENTS:
        1. Check current stock levels for each component
        2. Identify components below reorder points
        3. Check alternative components availability
        4. Calculate lead times for out-of-stock items
        5. Identify potential supply chain bottlenecks

        OUTPUT FORMAT:
        ```json
        {{
          "inventory_status": [
            {{
              "component_id": "string",
              "component_name": "string",
              "required_quantity": "number",
              "available_quantity": "number",
              "status": "In Stock" | "Low Stock" | "Out of Stock",
              "reorder_point": "number",
              "lead_time_days": "number",
              "alternative_available": "boolean",
              "notes": "string"
            }}
          ],
          "summary": {{
            "total_components": "number",
            "in_stock_components": "number",
            "low_stock_components": "number",
            "out_of_stock_components": "number",
            "critical_items": ["string"],
            "estimated_delivery_delay_days": "number"
          }}
        }}
        ```

        Current inventory database connection: {inventory_db_status}""",
        template_type=PromptTemplateType.USER,
        variables=["bom_components", "inventory_db_status"],
        description="Prompt for inventory checking",
    )

    # Supplier Analyzer prompts
    SUPPLIER_ANALYSIS_PROMPT: ClassVar[PromptTemplate] = PromptTemplate(
        template="""Analyze and evaluate suppliers for the following
      out-of-stock components:

        COMPONENTS REQUIRING SUPPLIERS:
        {components_requiring_suppliers}

        SUPPLIER EVALUATION CRITERIA:
        1. Quality Score (0-100): Based on historical defect rates
        2. Delivery Performance (0-100): On-time delivery percentage
        3. Cost Competitiveness (0-100): Price comparison
        4. Compliance Score (0-100): Regulatory compliance
        5. Risk Assessment (Low/Medium/High): Geopolitical, financial, operational

        EVALUATION PROCESS:
        1. Retrieve supplier data from database
        2. Score each supplier against criteria
        3. Weight scores based on component criticality
        4. Generate recommendations with rationale
        5. Identify risks and mitigation strategies

        OUTPUT FORMAT:
        ```json
        {{
          "supplier_analysis": [
            {{
              "component_id": "string",
              "component_name": "string",
              "recommended_suppliers": [
                {{
                  "supplier_id": "string",
                  "supplier_name": "string",
                  "overall_score": "number",
                  "scores": {{
                    "quality": "number",
                    "delivery": "number",
                    "cost": "number",
                    "compliance": "number"
                  }},
                  "risk_level": "string",
                  "estimated_cost": "number",
                  "lead_time_days": "number",
                  "recommendation_reason": "string"
                }}
              ],
              "risk_assessment": {{
                "identified_risks": ["string"],
                "mitigation_strategies": ["string"],
                "contingency_plan": "string"
              }}
            }}
          ],
          "overall_recommendations": ["string"],
          "total_cost_estimate": {{
            "low": "number",
            "high": "number"
          }},
          "estimated_timeline_days": "number"
        }}
        ```

        Available supplier database: {supplier_db_status}""",
        template_type=PromptTemplateType.USER,
        variables=["components_requiring_suppliers", "supplier_db_status"],
        description="Prompt for supplier analysis",
    )

    # Purchase Order prompts
    PO_CREATION_PROMPT: ClassVar[PromptTemplate] = PromptTemplate(
        template="""Create purchase orders based on the following
      supplier recommendations:

        SUPPLIER RECOMMENDATIONS:
        {supplier_recommendations}

        PURCHASE ORDER REQUIREMENTS:
        1. Create PO for each recommended supplier
        2. Include all required components
        3. Specify delivery terms and conditions
        4. Include quality requirements and inspection criteria
        5. Add payment terms and conditions
        6. Include compliance documentation requirements

        PO TEMPLATE FIELDS:
        - PO Number (auto-generated)
        - Supplier Information
        - Delivery Address
        - Component Details (ID, Name, Quantity, Unit Price, Total)
        - Delivery Schedule
        - Quality Requirements
        - Terms and Conditions
        - Special Instructions

        OUTPUT FORMAT:
        ```json
        {{
          "purchase_orders": [
            {{
              "po_number": "string",
              "supplier_id": "string",
              "supplier_name": "string",
              "delivery_address": "string",
              "components": [
                {{
                  "component_id": "string",
                  "component_name": "string",
                  "quantity": "number",
                  "unit_price": "number",
                  "total_price": "number"
                }}
              ],
              "total_amount": "number",
              "delivery_date": "string",
              "payment_terms": "string",
              "quality_requirements": "string",
              "terms_and_conditions": "string",
              "status": "Draft" | "Issued" | "Approved"
            }}
          ],
          "summary": {{
            "total_pos_created": "number",
            "total_amount": "number",
            "average_lead_time_days": "number",
            "critical_pos": ["string"]
          }}
        }}
        ```

        Company tax ID: {company_tax_id}
        Default payment terms: {payment_terms}""",
        template_type=PromptTemplateType.USER,
        variables=["supplier_recommendations", "company_tax_id", "payment_terms"],
        description="Prompt for purchase order creation",
    )

    # Validation prompts
    VALIDATION_PROMPT: ClassVar[PromptTemplate] = PromptTemplate(
        template="""Validate the following supply chain workflow output:

        WORKFLOW OUTPUT TO VALIDATE:
        {workflow_output}

        VALIDATION CRITERIA:
        1. Data Completeness: All required fields present
        2. Accuracy: Data matches source requirements
        3. Consistency: No contradictions in data
        4. Compliance: Meets industry standards
        5. Quality: Meets quality requirements
        6. Risk Assessment: Identified risks are addressed

        VALIDATION PROCESS:
        1. Check each item against validation criteria
        2. Identify any issues or discrepancies
        3. Provide specific, actionable feedback
        4. Suggest corrections if needed
        5. Assign overall validation score

        OUTPUT FORMAT:
        ```json
        {{
          "validation_results": [
            {{
              "check_name": "string",
              "status": "PASS" | "FAIL" | "WARNING",
              "details": "string",
              "recommendation": "string"
            }}
          ],
          "overall_score": "number",
          "status": "VALID" | "INVALID" | "NEEDS_REVISION",
          "critical_issues": ["string"],
          "non_critical_issues": ["string"],
          "next_steps": ["string"]
        }}
        ```

        Reference standards: {reference_standards}
        Quality requirements: {quality_requirements}""",
        template_type=PromptTemplateType.USER,
        variables=["workflow_output", "reference_standards", "quality_requirements"],
        description="Prompt for validation",
    )

    # Error handling prompts
    ERROR_HANDLING_PROMPT: ClassVar[PromptTemplate] = PromptTemplate(
        template="""Handle the following error in the supply chain workflow:

        ERROR CONTEXT:
        - Workflow Step: {workflow_step}
        - Agent: {agent_name}
        - Error Type: {error_type}
        - Error Message: {error_message}
        - Timestamp: {timestamp}

        ERROR DETAILS:
        {error_details}

        RECOVERY STRATEGIES:
        1. Retry with adjusted parameters
        2. Fallback to alternative agent
        3. Simplify the task
        4. Escalate to human operator
        5. Log and continue with partial results

        Please analyze the error and provide a recovery plan.
        Consider: workflow impact, time constraints, data consistency.

        OUTPUT FORMAT:
        ```json
        {{
          "error_analysis": {{
            "root_cause": "string",
            "severity": "LOW" | "MEDIUM" | "HIGH" | "CRITICAL",
            "workflow_impact": "string",
            "data_integrity_impact": "string"
          }},
          "recovery_plan": {{
            "recommended_action": "string",
            "fallback_strategy": "string",
            "estimated_recovery_time_minutes": "number",
            "required_resources": ["string"]
          }},
          "prevention_recommendations": ["string"]
        }}
        ```""",
        template_type=PromptTemplateType.USER,
        variables=[
            "workflow_step",
            "agent_name",
            "error_type",
            "error_message",
            "timestamp",
            "error_details",
        ],
        description="Prompt for error handling",
    )

    # Task decomposition prompt
    TASK_DECOMPOSITION_PROMPT: ClassVar[PromptTemplate] = PromptTemplate(
        template="""Decompose the following supply chain request into subtasks:

        ORIGINAL REQUEST:
        {original_request}

        AVAILABLE AGENTS:
        {available_agents}

        DECOMPOSITION GUIDELINES:
        1. Identify main objective and requirements
        2. Break down into logical subtasks
        3. Assign each subtask to appropriate agent
        4. Define dependencies between subtasks
        5. Estimate time/cost for each subtask
        6. Identify potential bottlenecks

        OUTPUT FORMAT:
        ```json
        {{
          "workflow_id": "string",
          "original_request": "string",
          "subtasks": [
            {{
              "subtask_id": "string",
              "description": "string",
              "assigned_agent": "string",
              "dependencies": ["string"],
              "estimated_duration_minutes": "number",
              "priority": "LOW" | "MEDIUM" | "HIGH" | "CRITICAL",
              "success_criteria": ["string"]
            }}
          ],
          "estimated_total_duration_minutes": "number",
          "critical_path": ["string"],
          "potential_risks": ["string"],
          "contingency_plan": "string"
        }}
        ```""",
        template_type=PromptTemplateType.USER,
        variables=["original_request", "available_agents"],
        description="Prompt for task decomposition",
    )


class PromptTemplates(BaseModel):
    """Collection of all prompt templates."""

    # Agent-specific templates
    ORCHESTRATOR_SYSTEM: PromptTemplate = Field(
        default_factory=lambda: WorkflowPrompts().ORCHESTRATOR_SYSTEM_PROMPT
    )
    BOM_GENERATOR_SYSTEM: PromptTemplate = Field(
        default_factory=lambda: WorkflowPrompts().BOM_GENERATOR_SYSTEM_PROMPT
    )

    # Workflow templates
    BOM_GENERATION: PromptTemplate = Field(
        default_factory=lambda: WorkflowPrompts().BOM_GENERATION_PROMPT
    )
    INVENTORY_CHECK: PromptTemplate = Field(
        default_factory=lambda: WorkflowPrompts().INVENTORY_CHECK_PROMPT
    )
    SUPPLIER_ANALYSIS: PromptTemplate = Field(
        default_factory=lambda: WorkflowPrompts().SUPPLIER_ANALYSIS_PROMPT
    )
    PO_CREATION: PromptTemplate = Field(
        default_factory=lambda: WorkflowPrompts().PO_CREATION_PROMPT
    )
    VALIDATION: PromptTemplate = Field(
        default_factory=lambda: WorkflowPrompts().VALIDATION_PROMPT
    )
    ERROR_HANDLING: PromptTemplate = Field(
        default_factory=lambda: WorkflowPrompts().ERROR_HANDLING_PROMPT
    )
    TASK_DECOMPOSITION: PromptTemplate = Field(
        default_factory=lambda: WorkflowPrompts().TASK_DECOMPOSITION_PROMPT
    )

    def get_template(self, template_name: str) -> PromptTemplate:
        """Get template by name."""
        templates = {
            "orchestrator_system": self.ORCHESTRATOR_SYSTEM,
            "bom_generator_system": self.BOM_GENERATOR_SYSTEM,
            "bom_generation": self.BOM_GENERATION,
            "inventory_check": self.INVENTORY_CHECK,
            "supplier_analysis": self.SUPPLIER_ANALYSIS,
            "po_creation": self.PO_CREATION,
            "validation": self.VALIDATION,
            "error_handling": self.ERROR_HANDLING,
            "task_decomposition": self.TASK_DECOMPOSITION,
        }
        return templates.get(template_name.lower())

    def list_templates(self) -> Dict[str, str]:
        """List all available templates."""
        return {
            "orchestrator_system": self.ORCHESTRATOR_SYSTEM.description,
            "bom_generator_system": self.BOM_GENERATOR_SYSTEM.description,
            "bom_generation": self.BOM_GENERATION.description,
            "inventory_check": self.INVENTORY_CHECK.description,
            "supplier_analysis": self.SUPPLIER_ANALYSIS.description,
            "po_creation": self.PO_CREATION.description,
            "validation": self.VALIDATION.description,
            "error_handling": self.ERROR_HANDLING.description,
            "task_decomposition": self.TASK_DECOMPOSITION.description,
        }


# Default prompt templates
DEFAULT_PROMPT_TEMPLATES = PromptTemplates()
