"""
Orchestrator Agent implementing the Orchestrator-Workers pattern.
Coordinates the supply chain workflow by letting the LLM call agent functions.
"""

import asyncio
import json
import logging
import uuid
from enum import Enum
from typing import Any, Dict, List, Optional
import textwrap

from semantic_kernel import Kernel
from semantic_kernel.connectors.ai import FunctionChoiceBehavior
from semantic_kernel.connectors.ai.open_ai import AzureChatPromptExecutionSettings
from semantic_kernel.contents import ChatHistory

from ..data_models.schemas import (
    AgentContext,
    AgentResponse,
    PriorityLevel,
)
from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class WorkflowType(Enum):
    """Types of supply chain workflows."""

    BOM_GENERATION = "bom_generation"
    INVENTORY_CHECK = "inventory_check"
    SUPPLIER_ANALYSIS = "supplier_analysis"
    PURCHASE_ORDER = "purchase_order"
    FULL_SUPPLY_CHAIN = "full_supply_chain"


class OrchestratorAgent(BaseAgent):
    """
    Main orchestrator agent using Auto Function Calling.
    Implements the Orchestrator-Workers pattern by letting the LLM automatically
    call the appropriate agent functions based on the workflow goal[citation:7].
    """

    def __init__(
        self,
        kernel: Optional[Kernel] = None,
        worker_agents: Optional[Dict[str, BaseAgent]] = None,
        **kwargs,
    ):
        # Pass Orchestrator as agent_type to BaseAgent

        from ..data_models.schemas import AgentType

        super().__init__(
            agent_type=AgentType.ORCHESTRATOR,
            kernel=kernel,
            name="orchestrator_agent",
            description="Orchestrates supply chain workflows",
            **kwargs,
        )

        # Worker agents that this orchestrator can delegate to
        self.worker_agents = worker_agents or {}

        # Workflow state tracking
        self.active_workflows: Dict[str, Dict[str, Any]] = {}
        self.workflow_history: List[Dict[str, Any]] = []

        logger.info("Initialized OrchestratorAgent")

    async def register_worker_functions(self):
        """Register all worker agent functions as kernel functions."""
        if not self.worker_agents:
            logger.warning("No worker agents to register")
            return

        for agent_name, agent in self.worker_agents.items():
            # Create a wrapper function for each agent's execute method
            agent_class = agent.__class__.__name__
            _kernel_fn_name = f"{agent_name}_execute"
            _kernel_fn_description = (
                f"Execute a task using the {agent_name} agent. "
                f"Use this for {agent_class} tasks."
            )

            @self.kernel_function(
                name=_kernel_fn_name,
                description=_kernel_fn_description,
            )
            async def agent_wrapper(
                task_description: str, context: Dict[str, Any]
            ) -> Dict[str, Any]:
                """Wrapper function that calls the actual agent's execute method."""
                agent_context = AgentContext(
                    input_data=context,
                    current_step=0,
                    total_steps=1,
                    priority=PriorityLevel.MEDIUM,
                )

                try:
                    # Call the actual agent's execute method
                    response = await agent.execute(agent_context)
                    return {
                        "success": response.success,
                        "message": response.message,
                        "data": response.data,
                        "agent_type": str(agent.agent_type),
                    }
                except Exception as e:
                    logger.error(f"Error in agent wrapper {agent_name}: {e}")
                    return {
                        "success": False,
                        "error": str(e),
                        "agent_type": str(agent.agent_type),
                    }

            # Add the wrapper function to the kernel.
            # Note: In practice, register these functions with the kernel properly.

    async def execute(self, context: AgentContext, **kwargs) -> AgentResponse:
        """
        Execute an orchestration workflow using Auto Function Calling.

        The orchestrator no longer manually sequences steps. It creates a prompt
        describing the goal; the kernel figures out which agent functions to call.
        """
        start_time = asyncio.get_event_loop().time()

        try:
            # Extract workflow parameters
            workflow_type = context.input_data.get("workflow_type", "full_supply_chain")
            product_name = context.input_data.get("product_name", "Unknown Product")
            quantity = context.input_data.get("quantity", 1)
            priority = context.input_data.get("priority", "medium")

            # Generate workflow ID
            workflow_id = self._generate_workflow_id()

            # Store as active workflow
            self.active_workflows[workflow_id] = {
                "workflow_id": workflow_id,
                "type": workflow_type,
                "status": "running",
                "start_time": start_time,
                "product_name": product_name,
                "priority": priority,
            }

            # Create the orchestration prompt based on workflow type
            orchestration_prompt = self._create_orchestration_prompt(
                workflow_type=workflow_type,
                product_name=product_name,
                quantity=quantity,
                priority=priority,
                workflow_id=workflow_id,
            )

            # Configure Auto Function Calling[citation:2][citation:7]
            execution_settings = AzureChatPromptExecutionSettings()
            execution_settings.function_choice_behavior = FunctionChoiceBehavior.Auto()
            # For more control, you can use:
            # FunctionChoiceBehavior.Auto(auto_invoke=True)

            # Create chat history with the orchestration goal
            chat_history = ChatHistory()
            chat_history.add_user_message(orchestration_prompt)

            # Get chat completion service
            chat_completion = self.kernel.get_service(
                type=self.kernel.get_service_by_type()
            )

            # Execute with Auto Function Calling[citation:7]
            # The kernel will automatically call the appropriate agent functions
            result = await chat_completion.get_chat_message_content(
                chat_history=chat_history,
                settings=execution_settings,
                kernel=self.kernel,
            )

            execution_time = asyncio.get_event_loop().time() - start_time

            # Update workflow status
            self.active_workflows[workflow_id].update(
                {
                    "status": "completed",
                    "end_time": asyncio.get_event_loop().time(),
                    "execution_time": execution_time,
                    "result": str(result),
                }
            )

            # Move to history
            self.workflow_history.append(self.active_workflows.pop(workflow_id))

            return AgentResponse(
                success=True,
                message=f"Workflow {workflow_id} completed successfully",
                data={
                    "workflow_id": workflow_id,
                    "result": str(result),
                    "execution_time": execution_time,
                    "workflow_type": workflow_type,
                },
                agent_type=self.agent_type,
                execution_time=execution_time,
            )

        except Exception as e:
            execution_time = asyncio.get_event_loop().time() - start_time
            logger.error(f"Orchestration failed: {e}")

            return AgentResponse(
                success=False,
                message=f"Orchestration failed: {str(e)}",
                data={"error": str(e)},
                agent_type=self.agent_type,
                execution_time=execution_time,
                error_details=str(e),
            )

    def _create_orchestration_prompt(
        self,
        workflow_type: str,
        product_name: str,
        quantity: int,
        priority: str,
        workflow_id: str,
    ) -> str:
        """Create a prompt describing the workflow goal."""

        prompts = {
            WorkflowType.BOM_GENERATION.value: textwrap.dedent(
                f"""
                Coordinate BOM creation.

                WORKFLOW GOAL: Generate BOM for '{product_name}', qty {quantity}.

                CONTEXT:
                - Workflow ID: {workflow_id}
                - Priority: {priority}
                - Date: {{$time.now}}

                AVAILABLE AGENT FUNCTIONS:
                1. bom_generator_execute - Creates BOM with component specs
                2. validator_execute - Validates BOM against standards
                3. resource_manager_execute - Checks resource availability

                INSTRUCTIONS:
                Analyze product requirements and call agents to create, validate,
                and finalize the BOM. Return the BOM document.
                """
            ),
            WorkflowType.INVENTORY_CHECK.value: textwrap.dedent(
                f"""
                Coordinate inventory verification.

                WORKFLOW GOAL: Check inventory for '{product_name}' components.

                CONTEXT:
                - Workflow ID: {workflow_id}
                - Priority: {priority}
                - Product: {product_name}
                - Quantity needed: {quantity}

                AVAILABLE AGENT FUNCTIONS:
                1. inventory_checker_execute - Checks stock levels
                2. validator_execute - Validates inventory data
                3. bom_generator_execute - Gets component list if missing

                INSTRUCTIONS:
                Determine required components, check inventory, and report shortages.
                Use parallel calls where helpful.
                """
            ),
            WorkflowType.SUPPLIER_ANALYSIS.value: textwrap.dedent(
                f"""
                Coordinate supplier evaluation.

                WORKFLOW GOAL: Select suppliers for '{product_name}' components.

                CONTEXT:
                - Workflow ID: {workflow_id}
                - Priority: {priority}
                - Product: {product_name}

                AVAILABLE AGENT FUNCTIONS:
                1. supplier_analyzer_execute - Evaluates supplier performance and price
                2. validator_execute - Validates supplier credentials
                3. inventory_checker_execute - Checks lead times

                INSTRUCTIONS:
                Evaluate suppliers for cost, quality, and lead time. Use iterative
                refinement to choose the best options.
                """
            ),
            WorkflowType.FULL_SUPPLY_CHAIN.value: textwrap.dedent(
                f"""
                Coordinate the complete end-to-end supply chain process.

                WORKFLOW GOAL: Complete supply chain for '{product_name}'.
                Quantity: {quantity}.

                CONTEXT:
                - Workflow ID: {workflow_id}
                - Priority: {priority}
                - Date: {{$time.now}}

                AVAILABLE AGENT FUNCTIONS:
                1. bom_generator_execute - Creates BOM
                2. inventory_checker_execute - Checks component availability
                3. supplier_analyzer_execute - Evaluates suppliers
                4. po_creator_execute - Creates purchase orders
                5. validator_execute - Validates each step
                6. resource_manager_execute - Manages resources

                INSTRUCTIONS:
                Coordinate the workflow from BOM generation to PO creation. Call agents
                in sequence to achieve the goal and handle constraints as they arise.
                """
            ),
        }

        return prompts.get(workflow_type, prompts[WorkflowType.FULL_SUPPLY_CHAIN.value])

    async def _check_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """Check the status of a workflow."""
        if workflow_id in self.active_workflows:
            return self.active_workflows[workflow_id]
        else:
            # Check history
            for workflow in self.workflow_history:
                if workflow.get("workflow_id") == workflow_id:
                    return workflow
            return {"error": f"Workflow {workflow_id} not found"}

    async def register_worker_agent(self, agent_name: str, agent: BaseAgent):
        """
        Register a worker agent with the orchestrator and add its execute method
        as a kernel function for Auto Function Calling[citation:7].
        """
        self.worker_agents[agent_name] = agent
        logger.info(f"Registering worker agent: {agent_name}")

        # Create a wrapper function that captures the agent instance
        async def agent_execute_wrapper(
            task_description: str, context_data: Optional[str] = None
        ) -> str:
            """
            Execute a task using the registered agent.

            Args:
                task_description: Description of the task to execute
                context_data: Optional JSON string with additional context

            Returns:
                JSON string with the agent's response
            """

            # Parse context data if provided
            input_data = {"task_description": task_description}
            if context_data:
                try:
                    additional_context = json.loads(context_data)
                    input_data.update(additional_context)
                except json.JSONDecodeError:
                    logger.warning(f"Failed to parse context_data for {agent_name}")

            # Create agent context
            agent_context = AgentContext(
                input_data=input_data,
                current_step=0,
                total_steps=1,
                priority=PriorityLevel.MEDIUM,
            )

            try:
                # Call the agent's execute method
                response = await agent.execute(agent_context)

                result = {
                    "success": response.success,
                    "message": response.message,
                    "agent_type": str(response.agent_type),
                    "execution_time": response.execution_time,
                }

                if not response.success and response.error_details:
                    result["error_details"] = response.error_details

                return json.dumps(result)

            except Exception as e:
                logger.error(f"Error executing {agent_name}: {e}")
                error_result = {
                    "success": False,
                    "message": f"Agent execution failed: {str(e)}",
                    "error": str(e),
                    "agent_type": str(agent.agent_type),
                }
                return json.dumps(error_result)

        # Register the wrapper function as a kernel function
        function_name = f"{agent_name}_execute"
        agent_class_name = agent.__class__.__name__
        function_description = (
            f"Execute a task using the {agent_name} agent ({agent_class_name}). "
            f"Description: {agent.description}"
        )

        # Use the kernel_function decorator to register
        decorated_function = self.kernel_function(
            name=function_name, description=function_description
        )(agent_execute_wrapper)

        # Add the function to the kernel's plugin
        try:
            # Add to the kernel's global functions
            self.kernel.add_function(
                plugin_name="orchestrator_workers", function=decorated_function
            )
            logger.info(f"Successfully registered kernel function: {function_name}")
        except Exception as e:
            logger.error(f"Failed to register kernel function {function_name}: {e}")
            raise

        logger.info(
            f"Registered worker agent: {agent_name} with Auto Function Calling support"
        )

    def _generate_workflow_id(self) -> str:
        """Generate a unique workflow ID."""
        return f"wf_{int(asyncio.get_event_loop().time())}_{uuid.uuid4().hex[:8]}"

    def get_workflow_summary(self) -> Dict[str, Any]:
        """Get summary of all workflows."""
        return {
            "active_workflows": len(self.active_workflows),
            "completed_workflows": len(self.workflow_history),
            "worker_agents": list(self.worker_agents.keys()),
            "orchestrator_type": "Auto Function Calling",
        }
