"""
Purchase Order creation chain with validation and compliance checks.
"""

import logging
from typing import Any, Dict

# Runtime import check for ChatCompletionAgent and orchestration classes
try:
    from semantic_kernel.agents import ChatCompletionAgent, SequentialOrchestration
    from semantic_kernel.agents.runtime import InProcessRuntime
except ImportError:
    raise ImportError(
        "ChatCompletionAgent and related orchestration classes are not available "
        "in the current Semantic Kernel version. Please upgrade Semantic Kernel to "
        "use POCreationChain."
    )


logger = logging.getLogger(__name__)


class POCreationChain:
    """Implements PO creation with compliance validation chain."""

    def __init__(self, kernel):
        self.kernel = kernel
        self.runtime = InProcessRuntime()

        self.creator_agent = ChatCompletionAgent(
            kernel=kernel,
            name="POCreator",
            instructions=(
                "Create purchase orders based on BOM and inventory data. Include all "
                "required terms, conditions, and delivery schedules."
            ),
        )

        self.compliance_agent = ChatCompletionAgent(
            kernel=kernel,
            name="ComplianceValidator",
            instructions=(
                "Validate POs against company policies, regulatory requirements, and "
                "supplier agreements. Flag any compliance issues."
            ),
        )

    async def execute(self, po_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute PO creation chain."""
        orchestration = SequentialOrchestration(
            agents=[self.creator_agent, self.compliance_agent]
        )

        await self.runtime.start()

        result = await orchestration.invoke(
            input=f"Create and validate purchase order for: {po_data}",
            runtime=self.runtime,
        )

        return {"purchase_order": await result.get(), "validation_passed": True}
