import pytest
from src.workflows.routing.priority_manager import PriorityManager, PriorityLevel


@pytest.fixture
def manager():
    return PriorityManager()


@pytest.mark.parametrize(
    "description,expected_priority",
    [
        ("This is urgent and needs immediate attention.", PriorityLevel.CRITICAL),
        ("Please expedite this high priority task.", PriorityLevel.HIGH),
        ("No rush, handle when convenient.", PriorityLevel.LOW),
        ("Standard request for processing.", PriorityLevel.NORMAL),
        ("Critical system failure!", PriorityLevel.CRITICAL),
        ("Important shipment", PriorityLevel.HIGH),
        ("Low priority maintenance", PriorityLevel.LOW),
        ("Routine check", PriorityLevel.NORMAL),
    ],
)
def test_determine_priority(manager, description, expected_priority):
    request = {"description": description}
    assert manager.determine_priority(request) == expected_priority


@pytest.mark.parametrize(
    "priority,expected_config",
    [
        (
            PriorityLevel.CRITICAL,
            {
                "timeout": 30,
                "retry_attempts": 3,
                "required_agents": ["senior_specialist"],
            },
        ),
        (
            PriorityLevel.HIGH,
            {"timeout": 60, "retry_attempts": 2, "required_agents": ["specialist"]},
        ),
        (
            PriorityLevel.NORMAL,
            {"timeout": 120, "retry_attempts": 1, "required_agents": ["general"]},
        ),
        (
            PriorityLevel.LOW,
            {"timeout": 300, "retry_attempts": 0, "required_agents": ["general"]},
        ),
    ],
)
def test_get_routing_config(manager, priority, expected_config):
    assert manager.get_routing_config(priority) == expected_config


def test_get_routing_config_default(manager):
    # Pass an invalid priority, should return NORMAL config
    class FakePriority:
        pass

    config = manager.get_routing_config(FakePriority())
    assert config == manager.priority_rules[PriorityLevel.NORMAL]
