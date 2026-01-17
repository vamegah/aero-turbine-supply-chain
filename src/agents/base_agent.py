# src/agents/base_agent.py
"""
Base Agent class providing common functionality for all agents.
Implements the core components from the course: Persona, Knowledge, Tools, Interaction.
"""

import logging
from abc import ABC
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from semantic_kernel import Kernel

from ..data_models.schemas import AgentResponse, AgentType

logger = logging.getLogger(__name__)


@dataclass
class AgentConfig:
    """Configuration for an agent."""

    name: str
    persona: str
    description: str
    capabilities: List[str] = field(default_factory=list)
    temperature: float = 0.1
    max_tokens: int = 2000
    timeout_seconds: int = 30
    retry_attempts: int = 3


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the AeroTurbine supply chain system.
    Implements the core agent components: Persona, Knowledge, Tools, Interaction.
    """

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        kernel: Optional[Kernel] = None,
        memory: Optional[Any] = None,
        tools: Optional[List[Callable]] = None,
        **kwargs,
    ):
        """
        Initialize the base agent.

        Args:
            config: Agent configuration
            kernel: Semantic Kernel instance
            memory: Semantic memory for knowledge
            tools: List of tools/functions the agent can use
        """
        # Allow tests to construct agents with minimal args (name/persona)
        if config is None:
            name = kwargs.get("name", "unnamed_agent")
            persona = kwargs.get("persona", "generalist")
            description = kwargs.get(
                "description", f"Agent {name} (auto-created config)"
            )
            self.config = AgentConfig(
                name=name, persona=persona, description=description
            )
        else:
            self.config = config
        self.kernel = kernel or self._create_default_kernel()
        self.memory = memory
        self.tools = tools or []
        self.conversation_history: List[Dict] = []
        self.execution_context: Dict[str, Any] = {}
        self.metrics: Dict[str, Any] = {
            "total_executions": 0,
            "successful_executions": 0,
            "average_execution_time": 0,
            "last_execution": None,
        }

        # Register tools if kernel is available
        if self.kernel and self.tools:
            self._register_tools()

        # Set up system prompt based on persona
        self._setup_system_prompt()

        logger.info(
            f"Initialized agent: {self.config.name} - {self.config.description}"
        )

    def _create_default_kernel(self) -> Kernel:
        """
        Create a default Semantic Kernel instance.
        This method sets up a minimal kernel with a default AzureChatCompletion service if environment variables are set.
        """
        import os

        from semantic_kernel import Kernel
        from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion

        kernel = Kernel()

        # Try to configure AzureChatCompletion if environment variables are present
        azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        azure_api_key = os.getenv("AZURE_OPENAI_API_KEY")
        azure_deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")
        azure_api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2023-05-15")

        if azure_endpoint and azure_api_key and azure_deployment:
            try:
                chat_service = AzureChatCompletion(
                    deployment_name=azure_deployment,
                    endpoint=azure_endpoint,
                    api_key=azure_api_key,
                    api_version=azure_api_version,
                )
                kernel.add_service(chat_service)
                logger.info("Default AzureChatCompletion service added to kernel.")
            except Exception as e:
                logger.warning(f"Could not add AzureChatCompletion to kernel: {e}")
        else:
            logger.info(
                "Azure OpenAI environment variables not set. Kernel created without chat completion service."
            )

        return kernel

    def _setup_system_prompt(self):
        """Setup the system prompt based on agent persona and capabilities."""
        self.system_prompt = f"""
        You are {self.config.name}, a specialized AI agent for AeroTurbine Solutions.
        
        PERSONA: {self.config.persona}
        
        CAPABILITIES:
        {chr(10).join(f'- {cap}' for cap in self.config.capabilities)}
        
        INSTRUCTIONS:
        1. Always operate within your defined capabilities
        2. Be precise and accurate in your responses
        3. When unsure, ask for clarification or delegate to appropriate agents
        4. Log all significant actions and decisions
        5. Validate inputs and outputs for quality assurance
        
        CURRENT CONTEXT:
        {self._get_context_summary()}
        """

    def _get_context_summary(self) -> str:
        """Get summary of current execution context."""
        if not self.execution_context:
            return "No active context."

        summary = []
        for key, value in self.execution_context.items():
            if isinstance(value, (str, int, float, bool)):
                summary.append(f"{key}: {value}")
            elif isinstance(value, dict):
                summary.append(f"{key}: {len(value)} items")

        return "\n".join(summary)

    def _register_tools(self):
        """Register tools with the Semantic Kernel."""
        for tool in self.tools:
            try:
                self.kernel.add_function(plugin_name=self.config.name, function=tool)
                logger.debug(f"Registered tool: {tool.__name__}")
            except Exception as e:
                logger.error(f"Failed to register tool {tool.__name__}: {e}")

    async def execute(
        self, task: str, context: Optional[Dict[str, Any]] = None, **kwargs
    ) -> AgentResponse:
        """
        Execute a task with the agent.

        Args:
            task: The task to execute
            context: Additional context for the task
            **kwargs: Additional parameters

        Returns:
            AgentResponse containing result and metadata
        """
        start_time = datetime.now()
        self.execution_context.update(context or {})
        self.metrics["total_executions"] += 1

        try:
            # Update system prompt with current context
            self._setup_system_prompt()

            # Execute the task
            result = await self._execute_internal(task, **kwargs)

            # Update metrics
            execution_time = (datetime.now() - start_time).total_seconds()
            self.metrics["successful_executions"] += 1
            self.metrics["average_execution_time"] = (
                self.metrics["average_execution_time"]
                * (self.metrics["successful_executions"] - 1)
                + execution_time
            ) / self.metrics["successful_executions"]
            self.metrics["last_execution"] = datetime.now().isoformat()

            # Log execution
            self._log_execution(task, result, execution_time, success=True)

            # Map class name to AgentType where possible
            class_name = self.__class__.__name__.lower()
            agent_type = AgentType.ORCHESTRATOR
            if "bom" in class_name:
                agent_type = AgentType.BOM_GENERATOR
            elif "inventory" in class_name:
                agent_type = AgentType.INVENTORY_CHECKER
            elif "supplier" in class_name:
                agent_type = AgentType.SUPPLIER_ANALYZER
            elif "po" in class_name or "po_creator" in class_name:
                agent_type = AgentType.PO_CREATOR
            elif "validator" in class_name:
                agent_type = AgentType.VALIDATOR
            elif "resource" in class_name:
                agent_type = AgentType.RESOURCE_MANAGER

            return AgentResponse(
                success=True,
                message="Task executed successfully",
                data=result if isinstance(result, dict) else {"result": result},
                agent_type=agent_type,
                execution_time=execution_time,
            )

        except NotImplementedError:
            # Allow subclasses to signal unimplemented internal execution
            raise
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"Agent {self.config.name} failed on task '{task}': {e}")

            # Log failed execution
            self._log_execution(task, str(e), execution_time, success=False)

            # Map class name to AgentType for error response as well
            class_name = self.__class__.__name__.lower()
            agent_type = AgentType.ORCHESTRATOR
            if "bom" in class_name:
                agent_type = AgentType.BOM_GENERATOR
            elif "inventory" in class_name:
                agent_type = AgentType.INVENTORY_CHECKER
            elif "supplier" in class_name:
                agent_type = AgentType.SUPPLIER_ANALYZER
            elif "po" in class_name or "po_creator" in class_name:
                agent_type = AgentType.PO_CREATOR
            elif "validator" in class_name:
                agent_type = AgentType.VALIDATOR
            elif "resource" in class_name:
                agent_type = AgentType.RESOURCE_MANAGER

            return AgentResponse(
                success=False,
                message=f"Agent execution failed: {str(e)}",
                error_details=str(e),
                agent_type=agent_type,
                execution_time=execution_time,
            )

    async def _execute_internal(self, task: str, **kwargs) -> Any:
        """
        Default internal execution method. Subclasses should override this.

        By default, raise NotImplementedError so tests can verify abstract behavior
        via the public `execute` wrapper.
        """
        raise NotImplementedError("_execute_internal must be implemented by subclasses")

    @property
    def name(self) -> str:
        return self.config.name

    @property
    def description(self) -> str:
        return self.config.description

    def add_to_history(self, message: Dict[str, Any]) -> None:
        """Add a message to the conversation history (test helper)."""
        self.conversation_history.append(message)

    def clear_history(self) -> None:
        """Clear the conversation history (test helper)."""
        self.conversation_history = []

    def _log_execution(
        self, task: str, result: Any, execution_time: float, success: bool
    ):
        """Log execution details."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "agent": self.config.name,
            "task": task[:100],  # Truncate long tasks
            "execution_time": execution_time,
            "success": success,
            "result_type": type(result).__name__,
        }

        self.conversation_history.append(log_entry)

        if success:
            logger.info(
                f"Agent {self.config.name} completed task in {execution_time:.2f}s"
            )
        else:
            logger.warning(
                f"Agent {self.config.name} failed task after {execution_time:.2f}s"
            )

    def get_metrics(self) -> Dict[str, Any]:
        """Get agent performance metrics."""
        return self.metrics.copy()

    def get_conversation_history(self, limit: int = 10) -> List[Dict]:
        """Get recent conversation history."""
        return self.conversation_history[-limit:]

    def reset_context(self):
        """Reset execution context."""
        self.execution_context = {}
        logger.info(f"Agent {self.config.name} context reset")

    async def validate_input(
        self, input_data: Any, schema: Optional[Dict] = None
    ) -> bool:
        """Validate input data against schema.

        Args:
            input_data: The data to validate.
            schema: Optional dictionary describing required fields and types.
                Example:
                {
                    "field1": str,
                    "field2": int,
                    "field3": {"type": list, "min_length": 1}
                }

        Returns:
            True if input_data matches the schema, False otherwise.
        """
        # Return a detailed validation result expected by unit tests
        result = {"is_valid": True, "errors": []}

        if input_data is None:
            result["is_valid"] = False
            result["errors"].append({"field": "input", "message": "Input is None"})
            return result

        if not schema:
            return result

        if not isinstance(input_data, dict):
            result["is_valid"] = False
            result["errors"].append(
                {"field": "input", "message": "Input must be a dict"}
            )
            return result

        # Support simple list of required field names
        if isinstance(schema, list):
            for key in schema:
                if key not in input_data:
                    result["is_valid"] = False
                    result["errors"].append(f"{key}: Missing required field")
            return result

        for key, requirement in schema.items():
            if key not in input_data:
                result["is_valid"] = False
                result["errors"].append(
                    {"field": key, "message": "Missing required field"}
                )
                continue

            value = input_data[key]

            # If requirement is a type
            if isinstance(requirement, type):
                if not isinstance(value, requirement):
                    result["is_valid"] = False
                    result["errors"].append(
                        {
                            "field": key,
                            "message": f"Expected type {requirement.__name__}",
                        }
                    )
                    continue

            # If requirement is a dict with more constraints
            elif isinstance(requirement, dict):
                req_type = requirement.get("type")
                if req_type and not isinstance(value, req_type):
                    result["is_valid"] = False
                    result["errors"].append(
                        {"field": key, "message": f"Expected type {req_type}"}
                    )
                    continue
                if req_type is list and "min_length" in requirement:
                    if (
                        not isinstance(value, list)
                        or len(value) < requirement["min_length"]
                    ):
                        result["is_valid"] = False
                        result["errors"].append(
                            {"field": key, "message": "List too short"}
                        )
                        continue
                if req_type is str and "min_length" in requirement:
                    if (
                        not isinstance(value, str)
                        or len(value) < requirement["min_length"]
                    ):
                        result["is_valid"] = False
                        result["errors"].append(
                            {"field": key, "message": "String too short"}
                        )
                        continue
                if req_type in (int, float) and "min_value" in requirement:
                    if (
                        not isinstance(value, (int, float))
                        or value < requirement["min_value"]
                    ):
                        result["is_valid"] = False
                        result["errors"].append(
                            {"field": key, "message": "Value too small"}
                        )
                        continue
                # Add more constraints as needed

            # If requirement is a tuple of allowed types
            elif isinstance(requirement, tuple):
                if not isinstance(value, requirement):
                    result["is_valid"] = False
                    result["errors"].append({"field": key, "message": "Incorrect type"})
                    continue

            # Otherwise, skip unknown requirement format

        return result

    async def validate_output(
        self, output_data: Any, criteria: Optional[List[str]] = None
    ) -> bool:
        """Validate output data against criteria."""
        if output_data is None:
            return False

        if not criteria:
            return True

        # Criteria can be a list of strings describing required properties or checks
        # We'll support simple checks: "not_empty", "is_dict", "has_keys:key1,key2", "is_positive", etc.
        for criterion in criteria:
            if criterion == "not_empty":
                if not output_data:
                    return False
            elif criterion == "is_dict":
                if not isinstance(output_data, dict):
                    return False
            elif criterion.startswith("has_keys:"):
                if not isinstance(output_data, dict):
                    return False
                required_keys = criterion.split(":", 1)[1].split(",")
                if not all(key in output_data for key in required_keys):
                    return False
            elif criterion == "is_positive":
                if not (isinstance(output_data, (int, float)) and output_data > 0):
                    return False
            # Add more criteria as needed

        return True


# Factory function for creating agents
def create_agent(
    agent_class, config: Optional[AgentConfig] = None, **kwargs
) -> BaseAgent:
    """
    Factory function to create agents with proper configuration.

    Args:
        agent_class: The agent class to instantiate
        config: Agent configuration
        **kwargs: Additional arguments for the agent

    Returns:
        Configured agent instance
    """
    # Allow callers to pass minimal kwargs (e.g., name/persona) and let BaseAgent
    # synthesize a default AgentConfig when `config` is None.
    return agent_class(config=config, **kwargs)
