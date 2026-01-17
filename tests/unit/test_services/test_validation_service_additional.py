import pytest

from src.services.validation_service import (
    ValidationService,
    ValidationRule,
    ValidationLevel,
)


@pytest.mark.asyncio
async def test_validate_with_rules_required_field():
    svc = ValidationService()

    rules = [
        ValidationRule(field="name", rule_type="required", message="Name is required")
    ]

    res = await svc.validate_with_rules(data={}, rules=rules)

    assert not res.is_valid
    assert any(e["field"] == "name" for e in res.errors)


@pytest.mark.asyncio
async def test_validate_with_rules_custom_email():
    svc = ValidationService()

    # Use built-in email validator registered by the service
    rules = [
        ValidationRule(
            field="contact_email", rule_type="email", message="Invalid email"
        )
    ]

    data = {"contact_email": "not-an-email"}

    res = await svc.validate_with_rules(data=data, rules=rules)

    assert not res.is_valid
    assert any("contact_email" == e.get("field") for e in res.errors)


@pytest.mark.asyncio
async def test_apply_custom_validators_noop():
    svc = ValidationService()

    res = await svc.apply_custom_validators({})

    assert res.is_valid
    assert res.errors == []
