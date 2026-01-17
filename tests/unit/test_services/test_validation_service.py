"""
Unit tests for Validation Service
"""

import pytest

from src.services.validation_service import ValidationService
from tests.fixtures.test_data import SAMPLE_BOM, SAMPLE_PURCHASE_ORDER


class TestValidationService:
    """Test suite for ValidationService"""

    @pytest.fixture
    def validation_service(self):
        return ValidationService()

    def test_bom_validation(self, validation_service):
        """Test BOM validation."""
        validation_result = validation_service.validate_bom(SAMPLE_BOM)

        assert validation_result["is_valid"]
        assert "components" in validation_result["details"]

    def test_purchase_order_validation(self, validation_service):
        """Test purchase order validation."""
        validation_result = validation_service.validate_purchase_order(
            SAMPLE_PURCHASE_ORDER
        )

        assert validation_result["is_valid"]
        assert "financial_validation" in validation_result["details"]

        def test_email_validation(self, validation_service):
            """Test email validation rule."""
            rules = [validation_service._custom_validators["email"]]
            valid_email = "user@example.com"
            invalid_email = "user@@example..com"
            is_valid, msg = validation_service._validate_email(valid_email)
            assert is_valid
            assert msg == ""
            is_valid, msg = validation_service._validate_email(invalid_email)
            assert not is_valid
            assert "@" in msg or "valid" in msg.lower()

        def test_phone_validation(self, validation_service):
            """Test phone validation rule."""
            valid_phone = "+1-800-555-1234"
            invalid_phone = "abc123"
            is_valid, msg = validation_service._validate_phone(valid_phone)
            assert is_valid
            assert msg == ""
            is_valid, msg = validation_service._validate_phone(invalid_phone)
            assert not is_valid
            assert "Invalid phone number format" in msg

        def test_part_number_validation(self, validation_service):
            """Test part number validation rule."""
            valid_part = "AB-123-456"
            invalid_part = "123-AB"
            is_valid, msg = validation_service._validate_part_number(valid_part)
            assert is_valid
            assert msg == ""
            is_valid, msg = validation_service._validate_part_number(invalid_part)
            assert not is_valid
            assert "Invalid part number format" in msg

        def test_quantity_validation(self, validation_service):
            """Test quantity validation rule."""
            assert validation_service._validate_quantity(10)[0]
            assert not validation_service._validate_quantity(-1)[0]
            assert not validation_service._validate_quantity("abc")[0]

        def test_price_validation(self, validation_service):
            """Test price validation rule."""
            assert validation_service._validate_price("12.34")[0]
            assert not validation_service._validate_price("-5")[0]
            assert not validation_service._validate_price("abc")[0]

        def test_json_validation(self, validation_service):
            """Test JSON validation rule."""
            valid_json = '{"key": "value"}'
            invalid_json = '{"key": value}'
            assert validation_service._validate_json(valid_json)[0]
            assert not validation_service._validate_json(invalid_json)[0]

        def test_regex_validation(self, validation_service):
            """Test regex validation rule."""
            pattern = r"^\d{3}-\d{2}-\d{4}$"
            valid_value = "123-45-6789"
            invalid_value = "abc-def-ghij"
            assert validation_service._validate_regex(valid_value, pattern=pattern)[0]
            assert not validation_service._validate_regex(
                invalid_value, pattern=pattern
            )[0]

        def test_date_range_validation(self, validation_service):
            """Test date range validation rule."""
            valid_range = {
                "start_date": "2024-01-01T00:00:00Z",
                "end_date": "2024-02-01T00:00:00Z",
            }
            invalid_range = {
                "start_date": "2024-03-01T00:00:00Z",
                "end_date": "2024-02-01T00:00:00Z",
            }
            assert validation_service._validate_date_range(valid_range)[0]
            assert not validation_service._validate_date_range(invalid_range)[0]

        def test_check_type(self, validation_service):
            """Test type checking utility."""
            assert validation_service._check_type("abc", "string")
            assert validation_service._check_type(123, "integer")
            assert validation_service._check_type(12.5, "float")
            assert validation_service._check_type(True, "boolean")
            assert validation_service._check_type([1, 2], "array")
            assert validation_service._check_type({"a": 1}, "object")
            assert not validation_service._check_type("abc", "integer")

        def test_check_range(self, validation_service):
            """Test range checking utility."""
            assert validation_service._check_range(5, min_val=1, max_val=10)
            assert not validation_service._check_range(0, min_val=1, max_val=10)
            assert not validation_service._check_range(11, min_val=1, max_val=10)

        def test_check_length(self, validation_service):
            """Test length checking utility."""
            assert validation_service._check_length("abcde", min_len=2, max_len=10)
            assert not validation_service._check_length("a", min_len=2)
            assert not validation_service._check_length("abcdefghijk", max_len=10)

        def test_register_custom_validator(self, validation_service):
            """Test registering a custom validator."""

            def always_fail(value, **kwargs):
                return False, "Always fails"

            validation_service.register_custom_validator("always_fail", always_fail)
            assert "always_fail" in validation_service._custom_validators
            is_valid, msg = validation_service._custom_validators["always_fail"]("test")
            assert not is_valid
            assert msg == "Always fails"

        def test_register_rules(self, validation_service):
            """Test registering validation rules."""
            rules = [validation_service._custom_validators["email"]]
            validation_service.register_rules("test_rules", [])
            assert "test_rules" in validation_service._rules

        @pytest.mark.asyncio
        async def test_cleanup(self, validation_service):
            """Test cleanup method."""
            validation_service._rules["dummy"] = []
            validation_service._schemas["dummy"] = {}
            validation_service._custom_validators["dummy"] = lambda x: (True, "")
            await validation_service.cleanup()
            assert not validation_service._rules
            assert not validation_service._schemas
            assert not validation_service._custom_validators
