"""
Priority management for routing high-priority tasks appropriately.
"""

import logging
from enum import Enum
from typing import Any, Dict

logger = logging.getLogger(__name__)


class PriorityLevel(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class PriorityManager:
    """Manages task priorities for routing decisions."""

    def __init__(self):
        self.priority_rules = {
            PriorityLevel.CRITICAL: {
                "timeout": 30,  # seconds
                "retry_attempts": 3,
                "required_agents": ["senior_specialist"],
            },
            PriorityLevel.HIGH: {
                "timeout": 60,
                "retry_attempts": 2,
                "required_agents": ["specialist"],
            },
            PriorityLevel.NORMAL: {
                "timeout": 120,
                "retry_attempts": 1,
                "required_agents": ["general"],
            },
            PriorityLevel.LOW: {
                "timeout": 300,
                "retry_attempts": 0,
                "required_agents": ["general"],
            },
        }

    def determine_priority(self, request: Dict[str, Any]) -> PriorityLevel:
        """Determine priority based on request content."""
        content = request.get("description", "").lower()

        # Priority determination logic
        if any(
            keyword in content
            for keyword in ["urgent", "asap", "critical", "emergency"]
        ):
            return PriorityLevel.CRITICAL
        elif any(
            keyword in content for keyword in ["high priority", "expedite", "important"]
        ):
            return PriorityLevel.HIGH
        elif any(
            keyword in content for keyword in ["low", "when convenient", "no rush"]
        ):
            return PriorityLevel.LOW
        else:
            return PriorityLevel.NORMAL

    def get_routing_config(self, priority: PriorityLevel) -> Dict[str, Any]:
        """Get routing configuration for a given priority level."""
        return self.priority_rules.get(
            priority, self.priority_rules[PriorityLevel.NORMAL]
        )
