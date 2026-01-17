# src/agents/validator_agent.py
"""
Validator Agent for quality assurance and validation.
Validates outputs from other agents against quality standards and business rules.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function

from ..data_models.schemas import ValidationResult
from .base_agent import AgentConfig, BaseAgent

logger = logging.getLogger(__name__)


class ValidationType(Enum):
    """Types of validation checks."""

    DATA_VALIDATION = "data_validation"
    BUSINESS_RULE = "business_rule"
    QUALITY_STANDARD = "quality_standard"
    COMPLIANCE = "compliance"
    FORMAT = "format"
    CONSISTENCY = "consistency"


@dataclass
class ValidationRule:
    """Validation rule definition."""

    rule_id: str
    rule_type: ValidationType
    description: str
    condition: str
    error_message: str
    severity: str  # high, medium, low
    applicable_to: List[str] = field(default_factory=list)  # Agent types or data types


class ValidatorAgent(BaseAgent):
    """
    Validator Agent specialized in quality assurance and validation.
    Validates outputs from all other agents against standards and rules.
    """

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        kernel: Optional[Kernel] = None,
        validation_rules: Optional[List[ValidationRule]] = None,
        quality_standards: Optional[Dict[str, Any]] = None,
        **kwargs,
    ):
        super().__init__(config, kernel, **kwargs)

        # Validation rules database
        self.validation_rules = validation_rules or self._load_default_rules()

        # Quality standards
        self.quality_standards = quality_standards or self._load_quality_standards()

        # Validation history
        self.validation_history: Dict[str, List[Dict[str, Any]]] = {}

        # Agent-specific validation profiles
        self.agent_profiles = self._load_agent_profiles()

        logger.info(
            "ValidatorAgent initialized with comprehensive validation capabilities"
        )

    def _load_default_rules(self) -> List[ValidationRule]:
        """Load default validation rules."""
        return [
            ValidationRule(
                rule_id="VAL-001",
                rule_type=ValidationType.DATA_VALIDATION,
                description="Required fields must not be empty",
                condition="required_fields_present == True",
                error_message="Missing required fields: {missing_fields}",
                severity="high",
                applicable_to=["all"],
            ),
            ValidationRule(
                rule_id="VAL-002",
                rule_type=ValidationType.BUSINESS_RULE,
                description="Purchase orders must have positive amounts",
                condition="total_amount > 0",
                error_message="Invalid purchase order amount: {total_amount}",
                severity="high",
                applicable_to=["POCreatorAgent", "purchase_orders"],
            ),
            ValidationRule(
                rule_id="VAL-003",
                rule_type=ValidationType.QUALITY_STANDARD,
                description="BOMs for critical components must include specifications",
                condition="component_type == 'critical' and has_specifications == True",
                error_message="Critical components missing specifications",
                severity="high",
                applicable_to=["BOMGeneratorAgent", "boms"],
            ),
            ValidationRule(
                rule_id="VAL-004",
                rule_type=ValidationType.COMPLIANCE,
                description="Aerospace suppliers must have AS9100 certification",
                condition="industry == 'aerospace' and has_as9100 == True",
                error_message="Aerospace supplier missing AS9100 certification",
                severity="high",
                applicable_to=["SupplierAnalyzerAgent", "suppliers"],
            ),
            ValidationRule(
                rule_id="VAL-005",
                rule_type=ValidationType.FORMAT,
                description="Dates must be in ISO 8601 format",
                condition="date_format_valid == True",
                error_message="Invalid date format: {date_field}",
                severity="medium",
                applicable_to=["all"],
            ),
            ValidationRule(
                rule_id="VAL-006",
                rule_type=ValidationType.CONSISTENCY,
                description="Quantities must match between related documents",
                condition="quantities_consistent == True",
                error_message="Quantity mismatch between {doc1} and {doc2}",
                severity="medium",
                applicable_to=["all"],
            ),
            ValidationRule(
                rule_id="VAL-007",
                rule_type=ValidationType.BUSINESS_RULE,
                description="Inventory levels must not be negative",
                condition="inventory_level >= 0",
                error_message="Negative inventory level: {inventory_level}",
                severity="high",
                applicable_to=["InventoryAgent", "inventory"],
            ),
            ValidationRule(
                rule_id="VAL-008",
                rule_type=ValidationType.QUALITY_STANDARD,
                description="Supplier scores must be between 0 and 100",
                condition="0 <= score <= 100",
                error_message="Invalid supplier score: {score}",
                severity="medium",
                applicable_to=["SupplierAnalyzerAgent", "supplier_scores"],
            ),
        ]

    def _load_quality_standards(self) -> Dict[str, Any]:
        """Load quality standards for validation."""
        return {
            "aerospace": {
                "min_quality_score": 85.0,
                "required_certifications": ["AS9100", "NADCAP"],
                "documentation_requirements": ["CofC", "material_cert", "test_reports"],
                "traceability_required": True,
            },
            "general_manufacturing": {
                "min_quality_score": 75.0,
                "required_certifications": ["ISO9001"],
                "documentation_requirements": ["CofC"],
                "traceability_required": False,
            },
            "data_quality": {
                "completeness_threshold": 0.95,
                "accuracy_threshold": 0.98,
                "consistency_threshold": 0.90,
                "timeliness_hours": 24,
            },
        }

    def _load_agent_profiles(self) -> Dict[str, Dict[str, Any]]:
        """Load validation profiles for different agent types."""
        return {
            "BOMGeneratorAgent": {
                "required_fields": ["id", "product_name", "components", "version"],
                "quality_metrics": ["completeness", "accuracy", "consistency"],
                "standards": ["aerospace"],
                "validation_focus": [
                    "structure",
                    "completeness",
                    "standards_compliance",
                ],
            },
            "InventoryAgent": {
                "required_fields": ["item_id", "quantity", "location", "status"],
                "quality_metrics": ["accuracy", "timeliness", "consistency"],
                "standards": ["data_quality"],
                "validation_focus": ["accuracy", "real_time_validation"],
            },
            "SupplierAnalyzerAgent": {
                "required_fields": [
                    "supplier_id",
                    "scores",
                    "evaluation_date",
                    "evaluator",
                ],
                "quality_metrics": ["completeness", "objectivity", "consistency"],
                "standards": ["aerospace", "general_manufacturing"],
                "validation_focus": ["scoring_consistency", "documentation"],
            },
            "POCreatorAgent": {
                "required_fields": [
                    "po_number",
                    "supplier",
                    "items",
                    "total_amount",
                    "status",
                ],
                "quality_metrics": ["completeness", "accuracy", "compliance"],
                "standards": ["aerospace", "general_manufacturing"],
                "validation_focus": [
                    "financial_accuracy",
                    "compliance",
                    "approval_workflow",
                ],
            },
            "OrchestratorAgent": {
                "required_fields": [
                    "workflow_id",
                    "status",
                    "start_time",
                    "agent_responsible",
                ],
                "quality_metrics": ["completeness", "timeliness", "efficiency"],
                "standards": ["data_quality"],
                "validation_focus": ["workflow_integrity", "agent_coordination"],
            },
        }

    async def _execute_internal(self, task: str, **kwargs) -> Dict[str, Any]:
        """
        Execute validation tasks.

        Args:
            task: Validation task
            **kwargs: Additional parameters

        Returns:
            Validation results
        """
        if task.startswith("validate_output"):
            return await self._validate_agent_output(**kwargs)
        elif task.startswith("validate_data"):
            return await self._validate_data(**kwargs)
        elif task.startswith("check_compliance"):
            return await self._check_compliance(**kwargs)
        elif task.startswith("audit_quality"):
            return await self._audit_quality(**kwargs)
        elif task.startswith("validate_workflow"):
            return await self._validate_workflow(**kwargs)
        else:
            return await self._handle_custom_validation_task(task, **kwargs)

    async def _validate_agent_output(self, **kwargs) -> Dict[str, Any]:
        """
        Validate output from any agent.

        Args:
            agent_type: Type of agent that generated the output
            agent_name: Name of the agent
            output_data: Output data to validate
            validation_type: Type of validation to perform

        Returns:
            Validation results
        """
        agent_type = kwargs.get("agent_type")
        agent_name = kwargs.get("agent_name", "unknown")
        output_data = kwargs.get("output_data", {})
        validation_type = kwargs.get("validation_type", "comprehensive")

        if not output_data:
            return {"success": False, "error": "No output data provided"}

        logger.info(f"Validating output from {agent_name} ({agent_type})")

        # Get agent-specific validation profile
        profile = self.agent_profiles.get(agent_type, {})

        # Perform validation based on type
        if validation_type == "comprehensive":
            validation_results = await self._perform_comprehensive_validation(
                output_data, agent_type, profile
            )
        elif validation_type == "quick":
            validation_results = await self._perform_quick_validation(
                output_data, agent_type, profile
            )
        elif validation_type == "compliance":
            validation_results = await self._perform_compliance_validation(
                output_data, agent_type, profile
            )
        else:
            validation_results = await self._perform_custom_validation(
                output_data, agent_type, profile, validation_type
            )

        # Calculate quality score
        quality_score = await self._calculate_quality_score(validation_results)

        # Determine overall validation status
        overall_status = self._determine_overall_status(validation_results)

        # Generate recommendations
        recommendations = await self._generate_validation_recommendations(
            validation_results
        )

        # Create validation result
        validation_result = ValidationResult(
            agent_type=agent_type,
            agent_name=agent_name,
            validation_timestamp=datetime.now().isoformat(),
            validation_type=validation_type,
            overall_status=overall_status,
            quality_score=quality_score,
            validation_results=validation_results,
            recommendations=recommendations,
            metadata={
                "validator": self.config.name,
                "rules_applied": len(validation_results),
                "success_rate": (
                    (
                        sum(1 for r in validation_results if r.get("passed", False))
                        / len(validation_results)
                    )
                    if validation_results
                    else 0
                ),
            },
        )

        # Store in history
        await self._store_validation_history(agent_name, validation_result)

        return {
            "success": True,
            "data": (
                validation_result.dict()
                if hasattr(validation_result, "dict")
                else validation_result
            ),
            "valid": overall_status == "valid",
            "quality_score": quality_score,
            "has_errors": any(
                r.get("severity") == "high" and not r.get("passed")
                for r in validation_results
            ),
        }

    async def _perform_comprehensive_validation(
        self, output_data: Dict[str, Any], agent_type: str, profile: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Perform comprehensive validation on agent output."""
        validation_results = []

        # 1. Required fields validation
        required_fields_result = await self._validate_required_fields(
            output_data, profile.get("required_fields", [])
        )
        validation_results.append(required_fields_result)

        # 2. Data format validation
        format_result = await self._validate_data_formats(output_data)
        validation_results.append(format_result)

        # 3. Business rule validation
        rule_results = await self._apply_business_rules(output_data, agent_type)
        validation_results.extend(rule_results)

        # 4. Quality standard validation
        standard_results = await self._validate_quality_standards(
            output_data, profile.get("standards", [])
        )
        validation_results.extend(standard_results)

        # 5. Consistency validation
        consistency_result = await self._validate_consistency(output_data, agent_type)
        validation_results.append(consistency_result)

        # 6. Completeness validation
        completeness_result = await self._validate_completeness(output_data, agent_type)
        validation_results.append(completeness_result)

        return validation_results

    async def _perform_quick_validation(
        self, output_data: Dict[str, Any], agent_type: str, profile: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Perform quick validation on agent output."""
        validation_results = []

        # 1. Required fields validation (critical only)
        critical_fields = [
            f
            for f in profile.get("required_fields", [])
            if f in ["id", "status", "timestamp"]
        ]
        required_fields_result = await self._validate_required_fields(
            output_data, critical_fields
        )
        validation_results.append(required_fields_result)

        # 2. Basic format validation
        format_result = await self._validate_basic_formats(output_data)
        validation_results.append(format_result)

        # 3. Critical business rules
        critical_rules = [r for r in self.validation_rules if r.severity == "high"]
        rule_results = await self._apply_specific_rules(output_data, critical_rules)
        validation_results.extend(rule_results)

        return validation_results

    async def _perform_compliance_validation(
        self, output_data: Dict[str, Any], agent_type: str, profile: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Perform compliance-focused validation."""
        validation_results = []

        # Apply compliance rules
        compliance_rules = [
            r for r in self.validation_rules if r.rule_type == ValidationType.COMPLIANCE
        ]
        rule_results = await self._apply_specific_rules(output_data, compliance_rules)
        validation_results.extend(rule_results)

        # Check standards compliance
        for standard in profile.get("standards", []):
            standard_result = await self._validate_against_standard(
                output_data, standard
            )
            validation_results.append(standard_result)

        return validation_results

    async def _perform_custom_validation(
        self,
        output_data: Dict[str, Any],
        agent_type: str,
        profile: Dict[str, Any],
        validation_type: str,
    ) -> List[Dict[str, Any]]:
        """Perform custom validation based on type."""
        # Custom validation logic based on validation_type
        validation_results = []

        if validation_type == "data_integrity":
            validation_results.append(await self._validate_data_integrity(output_data))

        elif validation_type == "temporal_consistency":
            validation_results.append(
                await self._validate_temporal_consistency(output_data)
            )

        elif validation_type == "cross_reference":
            validation_results.append(
                await self._validate_cross_references(output_data)
            )

        return validation_results

    async def _validate_required_fields(
        self, data: Dict[str, Any], required_fields: List[str]
    ) -> Dict[str, Any]:
        """Validate that required fields are present."""
        missing_fields = [fld for fld in required_fields if fld not in data]

        passed = len(missing_fields) == 0

        return {
            "validation_type": "required_fields",
            "passed": passed,
            "severity": "high",
            "details": {
                "required_fields": required_fields,
                "missing_fields": missing_fields,
                "present_fields": [f for f in required_fields if f in data],
            },
            "error_message": (
                f"Missing required fields: {missing_fields}" if missing_fields else None
            ),
            "timestamp": datetime.now().isoformat(),
        }

    async def _validate_data_formats(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate data formats."""
        format_issues = []

        # Check date formats
        date_fields = self._find_date_fields(data)
        for fld, value in date_fields:
            if not self._is_valid_date(value):
                format_issues.append(
                    {
                        "field": fld,
                        "value": value,
                        "issue": "invalid_date_format",
                        "expected_format": "ISO 8601",
                    }
                )

        # Check numeric fields
        numeric_fields = self._find_numeric_fields(data)
        for fld, value in numeric_fields:
            if not self._is_valid_number(value):
                format_issues.append(
                    {"field": fld, "value": value, "issue": "invalid_number_format"}
                )

        passed = len(format_issues) == 0

        return {
            "validation_type": "data_formats",
            "passed": passed,
            "severity": "medium",
            "details": {
                "format_issues": format_issues,
                "fields_checked": len(date_fields) + len(numeric_fields),
            },
            "error_message": (
                f"Format issues found: {len(format_issues)}" if format_issues else None
            ),
            "timestamp": datetime.now().isoformat(),
        }

    async def _validate_basic_formats(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate basic data formats."""
        # Quick format check focusing on critical fields
        passed = True
        issues = []

        # Check for obvious format issues
        for key, value in data.items():
            if isinstance(value, str):
                # Check for empty strings in important fields
                if key in ["id", "name", "status"] and value.strip() == "":
                    issues.append(f"Empty value in field: {key}")
                    passed = False

            # Check for None in critical fields
            if value is None and key in ["id", "timestamp"]:
                issues.append(f"None value in field: {key}")
                passed = False

        return {
            "validation_type": "basic_formats",
            "passed": passed,
            "severity": "medium",
            "details": {"issues": issues, "fields_checked": len(data)},
            "error_message": f"Basic format issues: {issues}" if issues else None,
            "timestamp": datetime.now().isoformat(),
        }

    async def _apply_business_rules(
        self, data: Dict[str, Any], agent_type: str
    ) -> List[Dict[str, Any]]:
        """Apply business rules to data."""
        results = []

        # Get applicable rules
        applicable_rules = [
            rule
            for rule in self.validation_rules
            if rule.rule_type == ValidationType.BUSINESS_RULE
            and (agent_type in rule.applicable_to or "all" in rule.applicable_to)
        ]

        for rule in applicable_rules:
            result = await self._apply_rule(rule, data)
            results.append(result)

        return results

    async def _apply_specific_rules(
        self, data: Dict[str, Any], rules: List[ValidationRule]
    ) -> List[Dict[str, Any]]:
        """Apply specific rules to data."""
        results = []

        for rule in rules:
            result = await self._apply_rule(rule, data)
            results.append(result)

        return results

    async def _validate_quality_standards(
        self, data: Dict[str, Any], standards: List[str]
    ) -> List[Dict[str, Any]]:
        """Validate against quality standards."""
        results = []

        for standard_name in standards:
            standard = self.quality_standards.get(standard_name, {})
            if standard:
                result = await self._validate_against_standard(data, standard_name)
                results.append(result)

        return results

    async def _validate_consistency(
        self, data: Dict[str, Any], agent_type: str
    ) -> Dict[str, Any]:
        """Validate data consistency."""
        consistency_issues = []

        # Check for internal consistency
        if agent_type == "BOMGeneratorAgent":
            # Check BOM consistency
            if "components" in data and "total_components" in data:
                actual_count = (
                    len(data["components"])
                    if isinstance(data["components"], list)
                    else 0
                )
                stated_count = data["total_components"]
                if actual_count != stated_count:
                    consistency_issues.append(
                        {
                            "issue": "component_count_mismatch",
                            "actual": actual_count,
                            "stated": stated_count,
                        }
                    )

        elif agent_type == "POCreatorAgent":
            # Check PO financial consistency
            if "items" in data and "financials" in data:
                items = data["items"]
                financials = data["financials"]

                # Calculate subtotal from items
                calculated_subtotal = sum(
                    item.get("quantity", 0) * item.get("unit_price", 0)
                    for item in items
                )
                stated_subtotal = financials.get("subtotal", 0)

                if abs(calculated_subtotal - stated_subtotal) > 0.01:
                    consistency_issues.append(
                        {
                            "issue": "subtotal_mismatch",
                            "calculated": calculated_subtotal,
                            "stated": stated_subtotal,
                        }
                    )

        passed = len(consistency_issues) == 0

        return {
            "validation_type": "consistency",
            "passed": passed,
            "severity": "medium",
            "details": {
                "consistency_issues": consistency_issues,
                "agent_type": agent_type,
            },
            "error_message": (
                f"Consistency issues: {len(consistency_issues)}"
                if consistency_issues
                else None
            ),
            "timestamp": datetime.now().isoformat(),
        }

    async def _validate_completeness(
        self, data: Dict[str, Any], agent_type: str
    ) -> Dict[str, Any]:
        """Validate data completeness."""
        completeness_score = 0
        total_fields = 0
        populated_fields = 0

        # Calculate completeness based on expected fields
        profile = self.agent_profiles.get(agent_type, {})
        expected_fields = profile.get("required_fields", [])

        for fld in expected_fields:
            total_fields += 1
            if fld in data and data[fld] not in [None, "", [], {}]:
                populated_fields += 1

        if total_fields > 0:
            completeness_score = populated_fields / total_fields

        passed = completeness_score >= 0.8  # 80% completeness threshold

        return {
            "validation_type": "completeness",
            "passed": passed,
            "severity": "medium",
            "details": {
                "completeness_score": completeness_score,
                "total_fields": total_fields,
                "populated_fields": populated_fields,
                "missing_fields": [
                    f
                    for f in expected_fields
                    if f not in data or data[f] in [None, "", [], {}]
                ],
            },
            "error_message": (
                f"Low completeness: {completeness_score:.2%}" if not passed else None
            ),
            "timestamp": datetime.now().isoformat(),
        }

    async def _validate_data_integrity(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate data integrity."""
        # Check for data corruption or manipulation
        passed = True
        issues = []

        # Check for extreme values
        for key, value in data.items():
            if isinstance(value, (int, float)):
                if abs(value) > 1e10:  # Unusually large values
                    issues.append(f"Extreme value in {key}: {value}")
                    passed = False

        return {
            "validation_type": "data_integrity",
            "passed": passed,
            "severity": "high",
            "details": {"integrity_issues": issues},
            "error_message": f"Data integrity issues: {issues}" if issues else None,
            "timestamp": datetime.now().isoformat(),
        }

    async def _validate_temporal_consistency(
        self, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate temporal consistency."""
        passed = True
        issues = []

        # Check for future dates in past events
        current_time = datetime.now()

        for key, value in data.items():
            if "date" in key.lower() or "time" in key.lower():
                if isinstance(value, str):
                    try:
                        date_value = datetime.fromisoformat(
                            value.replace("Z", "+00:00")
                        )
                        if date_value > current_time:
                            issues.append(f"Future date in {key}: {value}")
                            passed = False
                    except ValueError:
                        pass

        return {
            "validation_type": "temporal_consistency",
            "passed": passed,
            "severity": "medium",
            "details": {"temporal_issues": issues},
            "error_message": (
                f"Temporal consistency issues: {issues}" if issues else None
            ),
            "timestamp": datetime.now().isoformat(),
        }

    async def _validate_cross_references(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate cross-references between data elements."""
        # This would check references to other documents/entities
        passed = True
        issues = []

        # Example: Check if referenced IDs exist
        if "references" in data:
            for ref in data["references"]:
                if not await self._reference_exists(ref):
                    issues.append(f"Invalid reference: {ref}")
                    passed = False

        return {
            "validation_type": "cross_reference",
            "passed": passed,
            "severity": "medium",
            "details": {"reference_issues": issues},
            "error_message": f"Cross-reference issues: {issues}" if issues else None,
            "timestamp": datetime.now().isoformat(),
        }

    async def _apply_rule(
        self, rule: ValidationRule, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply a single validation rule to data."""
        # Simplified rule evaluation
        # In production, this would use a rules engine

        passed = True
        error_details = {}

        # Evaluate rule condition
        if rule.rule_id == "VAL-001":
            # Required fields check
            required_fields = ["id", "name", "timestamp"]
            missing = [f for f in required_fields if f not in data]
            passed = len(missing) == 0
            if not passed:
                error_details = {"missing_fields": missing}

        elif rule.rule_id == "VAL-002":
            # Positive amount check
            amount = data.get("total_amount", 0)
            passed = amount > 0
            if not passed:
                error_details = {"total_amount": amount}

        elif rule.rule_id == "VAL-007":
            # Non-negative inventory
            inventory = data.get("inventory_level", 0)
            passed = inventory >= 0
            if not passed:
                error_details = {"inventory_level": inventory}

        elif rule.rule_id == "VAL-008":
            # Score range check
            score = data.get("score", -1)
            passed = 0 <= score <= 100
            if not passed:
                error_details = {"score": score}

        # Default: assume passed for other rules
        else:
            passed = True

        return {
            "rule_id": rule.rule_id,
            "rule_description": rule.description,
            "rule_type": rule.rule_type.value,
            "passed": passed,
            "severity": rule.severity,
            "details": error_details,
            "error_message": (
                rule.error_message.format(**error_details) if not passed else None
            ),
            "timestamp": datetime.now().isoformat(),
        }

    async def _validate_against_standard(
        self, data: Dict[str, Any], standard_name: str
    ) -> Dict[str, Any]:
        """Validate data against a specific quality standard."""
        standard = self.quality_standards.get(standard_name, {})

        if not standard:
            return {
                "validation_type": f"standard_{standard_name}",
                "passed": True,
                "severity": "low",
                "details": {"error": f"Standard {standard_name} not found"},
                "error_message": f"Standard {standard_name} not configured",
                "timestamp": datetime.now().isoformat(),
            }

        passed = True
        violations = []

        if standard_name == "aerospace":
            # Check aerospace standards
            if data.get("industry") == "aerospace":
                certs = data.get("certifications", [])
                if "AS9100" not in certs:
                    violations.append("Missing AS9100 certification")
                    passed = False

        elif standard_name == "data_quality":
            # Check data quality standards
            completeness_threshold = standard.get("completeness_threshold", 0.95)
            accuracy_threshold = standard.get("accuracy_threshold", 0.98)

            # Calculate metrics
            completeness = await self._calculate_completeness(data)
            accuracy = await self._calculate_accuracy(data)

            if completeness < completeness_threshold:
                violations.append(
                    f"Completeness {completeness:.2%} below threshold {completeness_threshold:.2%}"
                )
                passed = False

            if accuracy < accuracy_threshold:
                violations.append(
                    f"Accuracy {accuracy:.2%} below threshold {accuracy_threshold:.2%}"
                )
                passed = False

        return {
            "validation_type": f"standard_{standard_name}",
            "passed": passed,
            "severity": "high" if standard_name == "aerospace" else "medium",
            "details": {
                "standard": standard_name,
                "violations": violations,
                "thresholds": {
                    k: v for k, v in standard.items() if isinstance(v, (int, float))
                },
            },
            "error_message": (
                f"Standard violations: {violations}" if violations else None
            ),
            "timestamp": datetime.now().isoformat(),
        }

    async def _calculate_quality_score(
        self, validation_results: List[Dict[str, Any]]
    ) -> float:
        """Calculate overall quality score from validation results."""
        if not validation_results:
            return 100.0  # Perfect score if nothing to validate

        total_weight = 0
        weighted_score = 0

        for result in validation_results:
            # Determine weight based on severity
            severity = result.get("severity", "medium")
            weight = {"high": 3, "medium": 2, "low": 1}.get(severity, 1)

            # Score for this validation (100 if passed, 0 if failed)
            score = 100 if result.get("passed", False) else 0

            total_weight += weight
            weighted_score += score * weight

        return weighted_score / total_weight if total_weight > 0 else 0

    def _determine_overall_status(
        self, validation_results: List[Dict[str, Any]]
    ) -> str:
        """Determine overall validation status."""
        if not validation_results:
            return "valid"

        # Check for high-severity failures
        high_severity_failures = [
            r
            for r in validation_results
            if r.get("severity") == "high" and not r.get("passed", False)
        ]

        if high_severity_failures:
            return "invalid"

        # Check for medium-severity failures
        medium_severity_failures = [
            r
            for r in validation_results
            if r.get("severity") == "medium" and not r.get("passed", False)
        ]

        if medium_severity_failures:
            return "needs_review"

        # All passed
        return "valid"

    async def _generate_validation_recommendations(
        self, validation_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate recommendations based on validation results."""
        recommendations = []

        for result in validation_results:
            if not result.get("passed", False):
                severity = result.get("severity", "medium")
                rule_desc = result.get("rule_description", "Validation failed")

                recommendation = {
                    "issue": rule_desc,
                    "severity": severity,
                    "suggestion": await self._get_fix_suggestion(result),
                    "priority": (
                        "high"
                        if severity == "high"
                        else "medium" if severity == "medium" else "low"
                    ),
                }
                recommendations.append(recommendation)

        return recommendations

    async def _get_fix_suggestion(self, validation_result: Dict[str, Any]) -> str:
        """Get fix suggestion for a validation failure."""
        rule_id = validation_result.get("rule_id", "")
        details = validation_result.get("details", {})

        suggestions = {
            "VAL-001": "Add missing required fields: {missing_fields}",
            "VAL-002": "Correct purchase order amount to positive value",
            "VAL-003": "Add specifications for critical components",
            "VAL-004": "Ensure aerospace suppliers have AS9100 certification",
            "VAL-005": "Format dates as ISO 8601 (YYYY-MM-DDTHH:MM:SS)",
            "VAL-006": "Reconcile quantities between related documents",
            "VAL-007": "Correct inventory levels to non-negative values",
            "VAL-008": "Ensure supplier scores are between 0 and 100",
        }

        suggestion = suggestions.get(
            rule_id, "Review and correct the validation failure"
        )

        # Format with details if available
        try:
            return suggestion.format(**details)
        except (KeyError, ValueError):
            return suggestion

    async def _store_validation_history(
        self, agent_name: str, validation_result: ValidationResult
    ):
        """Store validation result in history."""
        if agent_name not in self.validation_history:
            self.validation_history[agent_name] = []

        self.validation_history[agent_name].append(
            {
                "timestamp": datetime.now().isoformat(),
                "result": (
                    validation_result.dict()
                    if hasattr(validation_result, "dict")
                    else validation_result
                ),
                "validator": self.config.name,
            }
        )

        # Keep only last 50 validations per agent
        if len(self.validation_history[agent_name]) > 50:
            self.validation_history[agent_name] = self.validation_history[agent_name][
                -50:
            ]

    async def _calculate_completeness(self, data: Dict[str, Any]) -> float:
        """Calculate data completeness score."""
        if not data:
            return 0.0

        total_fields = len(data)
        populated_fields = sum(1 for v in data.values() if v not in [None, "", [], {}])

        return populated_fields / total_fields if total_fields > 0 else 0.0

    async def _calculate_accuracy(self, data: Dict[str, Any]) -> float:
        """Calculate data accuracy score."""
        # Simplified accuracy calculation
        # In production, this would compare against trusted sources

        # Check for obviously incorrect data
        accuracy_score = 100.0

        for key, value in data.items():
            if isinstance(value, (int, float)):
                # Check for impossible values
                if key == "quantity" and value < 0:
                    accuracy_score -= 10
                elif key == "probability" and not (0 <= value <= 1):
                    accuracy_score -= 10
                elif abs(value) > 1e10:  # Extremely large values
                    accuracy_score -= 5

        return max(0, accuracy_score) / 100.0

    def _find_date_fields(
        self, data: Dict[str, Any], parent_key: str = ""
    ) -> List[Tuple[str, str]]:
        """Find date fields in nested data."""
        date_fields = []

        for key, value in data.items():
            full_key = f"{parent_key}.{key}" if parent_key else key

            if isinstance(value, dict):
                date_fields.extend(self._find_date_fields(value, full_key))
            elif isinstance(value, str):
                # Check if field name suggests it's a date
                if any(
                    date_term in key.lower()
                    for date_term in ["date", "time", "timestamp", "created", "updated"]
                ):
                    date_fields.append((full_key, value))

        return date_fields

    def _find_numeric_fields(
        self, data: Dict[str, Any], parent_key: str = ""
    ) -> List[Tuple[str, Any]]:
        """Find numeric fields in nested data."""
        numeric_fields = []

        for key, value in data.items():
            full_key = f"{parent_key}.{key}" if parent_key else key

            if isinstance(value, dict):
                numeric_fields.extend(self._find_numeric_fields(value, full_key))
            elif isinstance(value, (int, float)):
                numeric_fields.append((full_key, value))

        return numeric_fields

    def _is_valid_date(self, date_str: str) -> bool:
        """Check if string is valid ISO 8601 date."""
        try:
            datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            return True
        except (ValueError, TypeError):
            return False

    def _is_valid_number(self, value: Any) -> bool:
        """Check if value is a valid number."""
        if isinstance(value, (int, float)):
            return True
        if isinstance(value, str):
            try:
                float(value)
                return True
            except ValueError:
                return False
        return False

    async def _reference_exists(self, reference: str) -> bool:
        """Check if a reference exists in the system."""
        # Mock implementation
        # In production, this would query databases
        return True

    async def _validate_data(self, **kwargs) -> Dict[str, Any]:
        """Validate arbitrary data against configured rules."""
        data = kwargs.get("data", {})
        validation_rules = kwargs.get("validation_rules", [])

        if not data:
            return {"success": False, "error": "No data provided"}

        # Use specified rules or all applicable rules
        if validation_rules:
            rules_to_apply = [
                r for r in self.validation_rules if r.rule_id in validation_rules
            ]
        else:
            rules_to_apply = self.validation_rules

        # Apply rules
        validation_results = []
        for rule in rules_to_apply:
            result = await self._apply_rule(rule, data)
            validation_results.append(result)

        # Calculate overall status
        overall_status = self._determine_overall_status(validation_results)
        quality_score = await self._calculate_quality_score(validation_results)

        return {
            "success": True,
            "data": {
                "validation_results": validation_results,
                "overall_status": overall_status,
                "quality_score": quality_score,
                "rules_applied": len(rules_to_apply),
                "passed_rules": sum(
                    1 for r in validation_results if r.get("passed", False)
                ),
                "failed_rules": sum(
                    1 for r in validation_results if not r.get("passed", False)
                ),
            },
        }

    async def _check_compliance(self, **kwargs) -> Dict[str, Any]:
        """Check compliance with specific regulations."""
        data = kwargs.get("data", {})
        regulations = kwargs.get("regulations", [])

        if not data:
            return {"success": False, "error": "No data provided"}

        compliance_results = []
        for regulation in regulations:
            result = await self._check_single_regulation(data, regulation)
            compliance_results.append(result)

        # Determine overall compliance status
        all_compliant = all(r.get("compliant", False) for r in compliance_results)

        return {
            "success": True,
            "data": {
                "compliance_results": compliance_results,
                "overall_compliant": all_compliant,
                "regulations_checked": regulations,
                "compliant_regulations": sum(
                    1 for r in compliance_results if r.get("compliant", False)
                ),
                "non_compliant_regulations": sum(
                    1 for r in compliance_results if not r.get("compliant", False)
                ),
            },
        }

    async def _check_single_regulation(
        self, data: Dict[str, Any], regulation: str
    ) -> Dict[str, Any]:
        """Check compliance with a single regulation."""
        # Mock implementation for different regulations
        compliant = True
        issues = []

        if regulation == "GDPR":
            # Check for PII handling
            pii_fields = ["email", "phone", "address", "ssn"]
            for fld in pii_fields:
                if fld in data and data[fld]:
                    # Check if consent exists
                    if f"{fld}_consent" not in data:
                        issues.append(f"Missing consent for {fld}")
                        compliant = False

        elif regulation == "ITAR":
            # Check for export controls
            if data.get("classification") == "controlled":
                if not data.get("export_license"):
                    issues.append("Missing export license for controlled item")
                    compliant = False

        elif regulation == "SOX":
            # Sarbanes-Oxley compliance
            financial_data = data.get("financials", {})
            if not financial_data.get("audited"):
                issues.append("Financial data not audited")
                compliant = False

        return {
            "regulation": regulation,
            "compliant": compliant,
            "issues": issues,
            "check_date": datetime.now().isoformat(),
        }

    async def _audit_quality(self, **kwargs) -> Dict[str, Any]:
        """Perform quality audit on agent outputs."""
        agent_name = kwargs.get("agent_name")
        time_period_days = kwargs.get("time_period_days", 30)

        # Get validation history for agent
        history = self.validation_history.get(agent_name, [])

        if not history:
            return {
                "success": False,
                "error": f"No validation history for agent: {agent_name}",
                "agent_name": agent_name,
            }

        # Filter by time period
        cutoff_date = datetime.now() - timedelta(days=time_period_days)
        recent_history = [
            h for h in history if datetime.fromisoformat(h["timestamp"]) > cutoff_date
        ]

        if not recent_history:
            return {
                "success": True,
                "data": {
                    "agent_name": agent_name,
                    "audit_period_days": time_period_days,
                    "total_validations": 0,
                    "message": "No validations in audit period",
                },
            }

        # Calculate audit metrics
        total_validations = len(recent_history)
        valid_count = sum(
            1 for h in recent_history if h["result"].get("overall_status") == "valid"
        )
        invalid_count = sum(
            1 for h in recent_history if h["result"].get("overall_status") == "invalid"
        )
        needs_review_count = sum(
            1
            for h in recent_history
            if h["result"].get("overall_status") == "needs_review"
        )

        # Calculate quality scores over time
        quality_scores = [h["result"].get("quality_score", 0) for h in recent_history]
        avg_quality_score = (
            (sum(quality_scores) / len(quality_scores)) if quality_scores else 0
        )

        # Identify common issues
        common_issues = await self._identify_common_issues(recent_history)

        # Generate audit report
        audit_report = {
            "agent_name": agent_name,
            "audit_period": {
                "days": time_period_days,
                "start_date": cutoff_date.isoformat(),
                "end_date": datetime.now().isoformat(),
            },
            "metrics": {
                "total_validations": total_validations,
                "valid_percentage": (
                    (valid_count / total_validations * 100)
                    if total_validations > 0
                    else 0
                ),
                "invalid_percentage": (
                    (invalid_count / total_validations * 100)
                    if total_validations > 0
                    else 0
                ),
                "needs_review_percentage": (
                    (needs_review_count / total_validations * 100)
                    if total_validations > 0
                    else 0
                ),
                "average_quality_score": avg_quality_score,
                "quality_score_trend": await self._calculate_trend(quality_scores),
            },
            "common_issues": common_issues,
            "recommendations": await self._generate_audit_recommendations(
                valid_count, invalid_count, avg_quality_score, common_issues
            ),
        }

        return {
            "success": True,
            "data": audit_report,
            "metadata": {
                "audit_timestamp": datetime.now().isoformat(),
                "auditor": self.config.name,
            },
        }

    async def _identify_common_issues(
        self, history: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Identify common validation issues from history."""
        issue_counts = {}

        for record in history:
            validation_results = record["result"].get("validation_results", [])
            for result in validation_results:
                if not result.get("passed", False):
                    rule_id = result.get("rule_id", "unknown")
                    issue_counts[rule_id] = issue_counts.get(rule_id, 0) + 1

        # Convert to list and sort by frequency
        common_issues = [
            {
                "rule_id": rule_id,
                "frequency": count,
                "description": next(
                    (
                        r.description
                        for r in self.validation_rules
                        if r.rule_id == rule_id
                    ),
                    "Unknown rule",
                ),
            }
            for rule_id, count in issue_counts.items()
        ]

        common_issues.sort(key=lambda x: x["frequency"], reverse=True)

        return common_issues[:5]  # Top 5 issues

    async def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend from list of values."""
        if len(values) < 2:
            return "insufficient_data"

        # Simple trend calculation
        first_half = values[: len(values) // 2]
        second_half = values[len(values) // 2 :]

        avg_first = sum(first_half) / len(first_half) if first_half else 0
        avg_second = sum(second_half) / len(second_half) if second_half else 0

        if avg_second > avg_first * 1.05:
            return "improving"
        elif avg_second < avg_first * 0.95:
            return "declining"
        else:
            return "stable"

    async def _generate_audit_recommendations(
        self,
        valid_count: int,
        invalid_count: int,
        avg_quality_score: float,
        common_issues: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Generate recommendations from audit results."""
        recommendations = []

        # Quality score recommendation
        if avg_quality_score < 80:
            recommendations.append(
                {
                    "type": "quality_improvement",
                    "priority": "high",
                    "recommendation": "Implement quality improvement measures",
                    "details": f"Average quality score is {avg_quality_score:.1f}% (target: 80%)",
                }
            )

        # Common issues recommendation
        if common_issues:
            top_issue = common_issues[0]
            recommendations.append(
                {
                    "type": "issue_resolution",
                    "priority": "medium",
                    "recommendation": f"Address most common issue: {top_issue['description']}",
                    "details": f"Issue {top_issue['rule_id']} occurred {top_issue['frequency']} times",
                }
            )

        # Validation process recommendation
        if invalid_count > 0:
            failure_rate = (
                invalid_count / (valid_count + invalid_count)
                if (valid_count + invalid_count) > 0
                else 0
            )
            if failure_rate > 0.1:  # 10% failure rate
                recommendations.append(
                    {
                        "type": "process_improvement",
                        "priority": "medium",
                        "recommendation": "Review and improve validation processes",
                        "details": f"Failure rate is {failure_rate:.1%} (target: <10%)",
                    }
                )

        return recommendations

    async def _validate_workflow(self, **kwargs) -> Dict[str, Any]:
        """Validate workflow execution and results."""
        workflow_data = kwargs.get("workflow_data", {})

        if not workflow_data:
            return {"success": False, "error": "No workflow data provided"}

        validation_results = []

        # Validate workflow structure
        structure_result = await self._validate_workflow_structure(workflow_data)
        validation_results.append(structure_result)

        # Validate workflow execution
        execution_result = await self._validate_workflow_execution(workflow_data)
        validation_results.append(execution_result)

        # Validate workflow results
        results_result = await self._validate_workflow_results(workflow_data)
        validation_results.append(results_result)

        # Calculate overall validation
        overall_status = self._determine_overall_status(validation_results)

        return {
            "success": True,
            "data": {
                "workflow_id": workflow_data.get("workflow_id", "unknown"),
                "validation_results": validation_results,
                "overall_status": overall_status,
                "workflow_valid": overall_status == "valid",
            },
        }

    async def _validate_workflow_structure(
        self, workflow_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate workflow structure."""
        passed = True
        issues = []

        required_fields = ["workflow_id", "workflow_type", "status", "stages"]
        for fld in required_fields:
            if fld not in workflow_data:
                issues.append(f"Missing field: {fld}")
                passed = False

        # Check stages structure
        stages = workflow_data.get("stages", [])
        if stages:
            for i, stage in enumerate(stages):
                if "name" not in stage or "status" not in stage:
                    issues.append(f"Stage {i} missing name or status")
                    passed = False

        return {
            "validation_type": "workflow_structure",
            "passed": passed,
            "severity": "high",
            "details": {"structure_issues": issues},
            "error_message": f"Workflow structure issues: {issues}" if issues else None,
            "timestamp": datetime.now().isoformat(),
        }

    async def _validate_workflow_execution(
        self, workflow_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate workflow execution."""
        passed = True
        issues = []

        # Check for execution errors
        errors = workflow_data.get("errors", [])
        if errors:
            issues.append(f"Execution errors: {len(errors)}")
            passed = False

        # Check for timeout
        if workflow_data.get("timed_out", False):
            issues.append("Workflow timed out")
            passed = False

        # Check stage completion
        stages = workflow_data.get("stages", [])
        completed_stages = [s for s in stages if s.get("status") == "completed"]
        if stages and len(completed_stages) < len(stages):
            issues.append(f"Incomplete stages: {len(stages) - len(completed_stages)}")
            passed = False

        return {
            "validation_type": "workflow_execution",
            "passed": passed,
            "severity": "high",
            "details": {"execution_issues": issues},
            "error_message": f"Workflow execution issues: {issues}" if issues else None,
            "timestamp": datetime.now().isoformat(),
        }

    async def _validate_workflow_results(
        self, workflow_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate workflow results."""
        passed = True
        issues = []

        # Check for results
        results = workflow_data.get("results", {})
        if not results:
            issues.append("No results generated")
            passed = False

        # Check result quality
        if results:
            success = results.get("success", False)
            if not success:
                issues.append("Workflow execution not successful")
                passed = False

            # Check for error messages
            if results.get("error"):
                issues.append(f"Result error: {results.get('error')}")
                passed = False

        return {
            "validation_type": "workflow_results",
            "passed": passed,
            "severity": "medium",
            "details": {"result_issues": issues},
            "error_message": f"Workflow result issues: {issues}" if issues else None,
            "timestamp": datetime.now().isoformat(),
        }

    async def _handle_custom_validation_task(
        self, task: str, **kwargs
    ) -> Dict[str, Any]:
        """Handle custom validation tasks."""
        # Use Semantic Kernel for custom tasks
        try:
            # Create a function for this specific task
            @kernel_function(name=task, description=f"Custom validation task: {task}")
            async def custom_validation_function(input: str) -> str:
                return f"Executed custom validation task: {task} with input: {input}"

            # Add to kernel and execute
            self.kernel.add_function(
                plugin_name="validation_custom_tasks",
                function=custom_validation_function,
            )

            result = await custom_validation_function(kwargs.get("input", ""))

            return {"success": True, "task": task, "result": result}

        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to execute custom validation task: {str(e)}",
            }

    async def get_validation_statistics(self) -> Dict[str, Any]:
        """Get validation statistics across all agents."""
        total_validations = 0
        agent_stats = {}

        for agent_name, history in self.validation_history.items():
            total_validations += len(history)

            if history:
                valid_count = sum(
                    1 for h in history if h["result"].get("overall_status") == "valid"
                )
                quality_scores = [h["result"].get("quality_score", 0) for h in history]
                avg_quality = (
                    sum(quality_scores) / len(quality_scores) if quality_scores else 0
                )

                agent_stats[agent_name] = {
                    "total_validations": len(history),
                    "valid_percentage": (
                        (valid_count / len(history) * 100) if history else 0
                    ),
                    "average_quality_score": avg_quality,
                    "last_validation": history[-1]["timestamp"] if history else None,
                }

        return {
            "total_validations": total_validations,
            "agents_validated": len(agent_stats),
            "agent_statistics": agent_stats,
            "overall_average_quality": (
                sum(stats["average_quality_score"] for stats in agent_stats.values())
                / len(agent_stats)
                if agent_stats
                else 0
            ),
        }
