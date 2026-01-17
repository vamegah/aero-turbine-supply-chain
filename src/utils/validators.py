"""
Data validation utilities for supply chain domain.
"""

import re
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class ValidationResult(BaseModel):
    """Result of validation."""

    is_valid: bool
    errors: List[str] = []
    warnings: List[str] = []
    data: Optional[Dict] = None


def validate_bom_data(bom_data: Dict) -> ValidationResult:
    """
    Validate Bill of Materials data.

    Args:
        bom_data: BOM data to validate

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    # Required fields
    required_fields = ["product_name", "product_code", "components"]
    for field in required_fields:
        if field not in bom_data:
            errors.append(f"Missing required field: {field}")

    if "components" in bom_data:
        components = bom_data["components"]
        if not isinstance(components, list):
            errors.append("Components must be a list")
        else:
            if len(components) == 0:
                warnings.append("BOM has no components")

            for i, component in enumerate(components):
                if not isinstance(component, dict):
                    errors.append(f"Component {i} must be a dictionary")
                    continue

                # Validate component fields
                comp_errors = validate_component(component, i)
                errors.extend(comp_errors)

    # Validate product code format
    if "product_code" in bom_data:
        product_code = bom_data["product_code"]
        if not re.match(r"^[A-Z]{2,4}-\d{3,6}$", product_code):
            warnings.append(
                f"Product code '{product_code}' doesn't follow standard format"
            )

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=bom_data if len(errors) == 0 else None,
    )


def validate_component(component: Dict, index: int) -> List[str]:
    """Validate individual component."""
    errors = []

    # Required fields for component
    required_fields = ["component_id", "component_name", "quantity", "unit_of_measure"]
    for field in required_fields:
        if field not in component:
            errors.append(f"Component {index}: Missing required field '{field}'")

    # Validate quantity
    if "quantity" in component:
        quantity = component["quantity"]
        if not isinstance(quantity, (int, float, Decimal)):
            errors.append(f"Component {index}: Quantity must be a number")
        elif quantity <= 0:
            errors.append(f"Component {index}: Quantity must be positive")

    # Validate lead time if present
    if "lead_time_days" in component:
        lead_time = component["lead_time_days"]
        if not isinstance(lead_time, (int, float, Decimal)):
            errors.append(f"Component {index}: Lead time must be a number")
        elif lead_time < 0:
            errors.append(f"Component {index}: Lead time cannot be negative")

    return errors


def validate_inventory_data(inventory_data: Dict) -> ValidationResult:
    """
    Validate inventory data.

    Args:
        inventory_data: Inventory data to validate

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    # Check structure
    if "inventory_status" not in inventory_data:
        errors.append("Missing 'inventory_status' field")
        return ValidationResult(is_valid=False, errors=errors, warnings=warnings)

    inventory_status = inventory_data["inventory_status"]
    if not isinstance(inventory_status, list):
        errors.append("'inventory_status' must be a list")
        return ValidationResult(is_valid=False, errors=errors, warnings=warnings)

    # Validate each item
    for i, item in enumerate(inventory_status):
        if not isinstance(item, dict):
            errors.append(f"Inventory item {i} must be a dictionary")
            continue

        # Required fields
        required_fields = ["component_id", "available_quantity", "status"]
        for field in required_fields:
            if field not in item:
                errors.append(f"Inventory item {i}: Missing required field '{field}'")

        # Validate quantity
        if "available_quantity" in item:
            quantity = item["available_quantity"]
            if not isinstance(quantity, (int, float, Decimal)):
                errors.append(
                    f"Inventory item {i}: Available quantity must be a number"
                )
            elif quantity < 0:
                errors.append(
                    f"Inventory item {i}: Available quantity cannot be negative"
                )

        # Validate status
        if "status" in item:
            status = item["status"]
            valid_statuses = ["In Stock", "Low Stock", "Out of Stock", "Discontinued"]
            if status not in valid_statuses:
                warnings.append(
                    f"Inventory item {i}: Status '{status}' is not standard"
                )

    # Validate summary if present
    if "summary" in inventory_data:
        summary = inventory_data["summary"]
        if not isinstance(summary, dict):
            errors.append("Summary must be a dictionary")
        else:
            # Check summary fields
            summary_fields = [
                "total_components",
                "in_stock_components",
                "out_of_stock_components",
            ]
            for field in summary_fields:
                if field in summary:
                    value = summary[field]
                    if not isinstance(value, (int, float, Decimal)):
                        errors.append(f"Summary field '{field}' must be a number")
                    elif value < 0:
                        errors.append(f"Summary field '{field}' cannot be negative")

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=inventory_data if len(errors) == 0 else None,
    )


def validate_supplier_data(supplier_data: Dict) -> ValidationResult:
    """
    Validate supplier data.

    Args:
        supplier_data: Supplier data to validate

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    # Check structure
    if "supplier_analysis" not in supplier_data:
        errors.append("Missing 'supplier_analysis' field")
        return ValidationResult(is_valid=False, errors=errors, warnings=warnings)

    supplier_analysis = supplier_data["supplier_analysis"]
    if not isinstance(supplier_analysis, list):
        errors.append("'supplier_analysis' must be a list")
        return ValidationResult(is_valid=False, errors=errors, warnings=warnings)

    # Validate each analysis
    for i, analysis in enumerate(supplier_analysis):
        if not isinstance(analysis, dict):
            errors.append(f"Supplier analysis {i} must be a dictionary")
            continue

        # Check component information
        if "component_id" not in analysis:
            errors.append(f"Supplier analysis {i}: Missing 'component_id'")

        # Validate recommended suppliers
        if "recommended_suppliers" in analysis:
            suppliers = analysis["recommended_suppliers"]
            if not isinstance(suppliers, list):
                errors.append(
                    f"Supplier analysis {i}: 'recommended_suppliers' must be a list"
                )
            else:
                for j, supplier in enumerate(suppliers):
                    if not isinstance(supplier, dict):
                        errors.append(
                            f"Supplier analysis {i}, supplier {j}: Must be a dictionary"
                        )
                        continue

                    # Validate supplier scores
                    if "scores" in supplier:
                        scores = supplier["scores"]
                        if not isinstance(scores, dict):
                            msg = (
                                f"Supplier analysis {i}, supplier {j}: "
                                + "Scores must be a dictionary"
                            )
                            errors.append(msg)
                        else:
                            # Validate score ranges (0-100)
                            score_fields = ["quality", "delivery", "cost", "compliance"]
                            for field in score_fields:
                                if field in scores:
                                    score = scores[field]
                                    if not isinstance(score, (int, float, Decimal)):
                                        msg = (
                                            f"Supplier analysis {i}, supplier {j}: Score '{field}' "
                                            + "must be a number"
                                        )
                                        errors.append(msg)
                                    elif score < 0 or score > 100:
                                        msg = (
                                            f"Supplier analysis {i}, supplier {j}: Score '{field}' "
                                            + "should be between 0 and 100"
                                        )
                                        warnings.append(msg)

                    # Validate risk level
                    if "risk_level" in supplier:
                        risk_level = supplier["risk_level"]
                        valid_risks = ["Low", "Medium", "High", "Critical"]
                        if risk_level not in valid_risks:
                            msg = (
                                f"Supplier analysis {i}, supplier {j}: Risk level '{risk_level}' "
                                + "is not standard"
                            )
                            warnings.append(msg)

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=supplier_data if len(errors) == 0 else None,
    )


def validate_purchase_order(po_data: Dict) -> ValidationResult:
    """
    Validate purchase order data.

    Args:
        po_data: Purchase order data to validate

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    # Check structure
    if "purchase_orders" not in po_data:
        errors.append("Missing 'purchase_orders' field")
        return ValidationResult(is_valid=False, errors=errors, warnings=warnings)

    purchase_orders = po_data["purchase_orders"]
    if not isinstance(purchase_orders, list):
        errors.append("'purchase_orders' must be a list")
        return ValidationResult(is_valid=False, errors=errors, warnings=warnings)

    # Validate each purchase order
    for i, po in enumerate(purchase_orders):
        if not isinstance(po, dict):
            errors.append(f"Purchase order {i} must be a dictionary")
            continue

        # Required fields
        required_fields = [
            "po_number",
            "supplier_id",
            "supplier_name",
            "components",
            "total_amount",
        ]
        for field in required_fields:
            if field not in po:
                errors.append(f"Purchase order {i}: Missing required field '{field}'")

        # Validate components
        if "components" in po:
            components = po["components"]
            if not isinstance(components, list):
                errors.append(f"Purchase order {i}: Components must be a list")
            else:
                for j, component in enumerate(components):
                    if not isinstance(component, dict):
                        errors.append(
                            f"Purchase order {i}, component {j}: Must be a dictionary"
                        )
                        continue

                    # Validate component fields
                    comp_fields = [
                        "component_id",
                        "component_name",
                        "quantity",
                        "unit_price",
                    ]
                    for field in comp_fields:
                        if field not in component:
                            msg = (
                                f"Purchase order {i}, component {j}: "
                                + f"Missing field '{field}'"
                            )
                            errors.append(msg)

                    # Validate numeric fields
                    numeric_fields = ["quantity", "unit_price", "total_price"]
                    for field in numeric_fields:
                        if field in component:
                            value = component[field]
                            if not isinstance(value, (int, float, Decimal)):
                                msg = (
                                    f"Purchase order {i}, component {j}: '{field}' "
                                    + "must be a number"
                                )
                                errors.append(msg)
                            elif value < 0:
                                msg = (
                                    f"Purchase order {i}, component {j}: '{field}' "
                                    + "cannot be negative"
                                )
                                errors.append(msg)

        # Validate total amount
        if "total_amount" in po:
            total = po["total_amount"]
            if not isinstance(total, (int, float, Decimal)):
                errors.append(f"Purchase order {i}: Total amount must be a number")
            elif total <= 0:
                warnings.append(f"Purchase order {i}: Total amount is zero or negative")

        # Validate delivery date format if present
        if "delivery_date" in po:
            delivery_date = po["delivery_date"]
            try:
                datetime.strptime(delivery_date, "%Y-%m-%d")
            except ValueError:
                msg = (
                    f"Purchase order {i}: Delivery date '{delivery_date}' "
                    + "not in YYYY-MM-DD format"
                )
                warnings.append(msg)

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=po_data if len(errors) == 0 else None,
    )


def validate_workflow_input(input_data: Dict) -> ValidationResult:
    """
    Validate workflow input data.

    Args:
        input_data: Workflow input data

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    # Check for required workflow fields
    if "workflow_type" not in input_data:
        errors.append("Missing 'workflow_type' field")

    if "request_id" not in input_data:
        warnings.append("Missing 'request_id' field - generating one automatically")

    # Validate workflow type
    valid_workflows = [
        "bom_generation",
        "inventory_check",
        "supplier_analysis",
        "purchase_order",
        "full_supply_chain",
    ]

    if "workflow_type" in input_data:
        workflow_type = input_data["workflow_type"]
        if workflow_type not in valid_workflows:
            errors.append(f"Invalid workflow type: '{workflow_type}'")

    # Validate product information for BOM workflows
    if input_data.get("workflow_type") in ["bom_generation", "full_supply_chain"]:
        if "product_info" not in input_data:
            errors.append("Missing 'product_info' for BOM generation")
        elif isinstance(input_data["product_info"], dict):
            product_info = input_data["product_info"]
            if "name" not in product_info:
                errors.append("Product info missing 'name'")
            if "description" not in product_info:
                warnings.append("Product info missing 'description'")

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=input_data if len(errors) == 0 else None,
    )


def validate_agent_output(output_data: Dict, agent_type: str) -> ValidationResult:
    """
    Validate agent output based on agent type.

    Args:
        output_data: Agent output data
        agent_type: Type of agent that produced the output

    Returns:
        Validation result
    """
    # Map agent types to validation functions
    validation_map = {
        "bom_generator": validate_bom_data,
        "inventory_checker": validate_inventory_data,
        "supplier_analyzer": validate_supplier_data,
        "po_creator": validate_purchase_order,
    }

    if agent_type in validation_map:
        return validation_map[agent_type](output_data)

    # Default validation for other agents
    errors = []

    if not isinstance(output_data, dict):
        errors.append(f"Agent '{agent_type}' output must be a dictionary")

    if "status" not in output_data:
        warnings = ["Output missing 'status' field"]
    else:
        warnings = []

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=output_data if len(errors) == 0 else None,
    )


def validate_compliance(data: Dict, standards: List[str]) -> ValidationResult:
    """
    Validate compliance with industry standards.

    Args:
        data: Data to validate
        standards: List of compliance standards

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    # Aerospace-specific compliance checks
    aerospace_standards = ["AS9100", "ISO9001", "NADCAP", "ITAR"]

    for standard in standards:
        if standard in aerospace_standards:
            # AS9100 specific validations
            if standard == "AS9100":
                if "quality_requirements" not in data:
                    warnings.append("AS9100: Missing explicit quality requirements")

                if "traceability" not in data:
                    warnings.append("AS9100: Traceability information recommended")

            # ISO9001 specific validations
            elif standard == "ISO9001":
                if "process_documentation" not in data:
                    warnings.append("ISO9001: Process documentation recommended")

            # ITAR specific validations
            elif standard == "ITAR":
                if "export_control" not in data:
                    warnings.append("ITAR: Export control classification missing")

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=data if len(errors) == 0 else None,
    )


def validate_risk_assessment(risk_data: Dict) -> ValidationResult:
    """
    Validate risk assessment data.

    Args:
        risk_data: Risk assessment data

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    # Check structure
    if "identified_risks" not in risk_data:
        errors.append("Missing 'identified_risks' field")

    if "mitigation_strategies" not in risk_data:
        warnings.append("Missing 'mitigation_strategies' field")

    # Validate risk levels if present
    if "risk_levels" in risk_data:
        risk_levels = risk_data["risk_levels"]
        if not isinstance(risk_levels, dict):
            errors.append("'risk_levels' must be a dictionary")
        else:
            for risk, level in risk_levels.items():
                valid_levels = ["Low", "Medium", "High", "Critical"]
                if level not in valid_levels:
                    warnings.append(f"Risk '{risk}' has non-standard level: '{level}'")

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=risk_data if len(errors) == 0 else None,
    )


def validate_cost_estimate(cost_data: Dict) -> ValidationResult:
    """
    Validate cost estimate data.

    Args:
        cost_data: Cost estimate data

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    # Check for cost range
    if "estimated_cost_range" not in cost_data:
        errors.append("Missing 'estimated_cost_range' field")
    else:
        cost_range = cost_data["estimated_cost_range"]
        if not isinstance(cost_range, dict):
            errors.append("'estimated_cost_range' must be a dictionary")
        else:
            if "low" not in cost_range or "high" not in cost_range:
                errors.append("Cost range must contain 'low' and 'high' values")
            else:
                low = cost_range["low"]
                high = cost_range["high"]

                if not isinstance(low, (int, float, Decimal)):
                    errors.append("Cost range 'low' must be a number")
                if not isinstance(high, (int, float, Decimal)):
                    errors.append("Cost range 'high' must be a number")

                if isinstance(low, (int, float, Decimal)) and isinstance(
                    high, (int, float, Decimal)
                ):
                    if low > high:
                        errors.append("Cost range 'low' cannot be greater than 'high'")
                    if low < 0 or high < 0:
                        errors.append("Costs cannot be negative")

    # Check currency if present
    if "currency" in cost_data:
        currency = cost_data["currency"]
        valid_currencies = ["USD", "EUR", "GBP", "JPY", "CAD", "AUD"]
        if currency not in valid_currencies:
            warnings.append(f"Currency '{currency}' is not in standard list")

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=cost_data if len(errors) == 0 else None,
    )


def validate_lead_time(lead_time_data: Dict) -> ValidationResult:
    """
    Validate lead time data.

    Args:
        lead_time_data: Lead time data

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    # Check required fields
    if "lead_time_days" not in lead_time_data:
        errors.append("Missing 'lead_time_days' field")
    else:
        lead_time = lead_time_data["lead_time_days"]
        if not isinstance(lead_time, (int, float, Decimal)):
            errors.append("Lead time must be a number")
        elif lead_time < 0:
            errors.append("Lead time cannot be negative")
        elif lead_time > 365:  # More than a year
            warnings.append("Lead time exceeds 1 year - consider alternative suppliers")

    # Check buffer if present
    if "buffer_days" in lead_time_data:
        buffer = lead_time_data["buffer_days"]
        if not isinstance(buffer, (int, float, Decimal)):
            errors.append("Buffer days must be a number")
        elif buffer < 0:
            warnings.append("Buffer days is negative")
        elif buffer > 30:
            warnings.append(
                "Buffer exceeds 30 days - may indicate unreliable estimates"
            )

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=lead_time_data if len(errors) == 0 else None,
    )


def validate_quality_requirements(quality_data: Dict) -> ValidationResult:
    """
    Validate quality requirements data.

    Args:
        quality_data: Quality requirements data

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    # Check for required quality fields
    if "quality_standards" not in quality_data:
        warnings.append("Missing 'quality_standards' field")
    elif isinstance(quality_data["quality_standards"], list):
        standards = quality_data["quality_standards"]
        if len(standards) == 0:
            warnings.append("No quality standards specified")

    # Validate inspection criteria if present
    if "inspection_criteria" in quality_data:
        criteria = quality_data["inspection_criteria"]
        if not isinstance(criteria, list):
            errors.append("'inspection_criteria' must be a list")
        elif len(criteria) == 0:
            warnings.append("No inspection criteria specified")

    # Validate acceptance criteria if present
    if "acceptance_criteria" in quality_data:
        acceptance = quality_data["acceptance_criteria"]
        if not isinstance(acceptance, dict):
            errors.append("'acceptance_criteria' must be a dictionary")
        else:
            if "defect_rate" in acceptance:
                defect_rate = acceptance["defect_rate"]
                if not isinstance(defect_rate, (int, float, Decimal)):
                    errors.append("Defect rate must be a number")
                elif defect_rate < 0 or defect_rate > 100:
                    errors.append("Defect rate must be between 0 and 100")

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=quality_data if len(errors) == 0 else None,
    )


def validate_quantity(
    quantity: Any, min_value: float = 0, max_value: Optional[float] = None
) -> ValidationResult:
    """
    Validate quantity value.

    Args:
        quantity: Quantity to validate
        min_value: Minimum allowed value
        max_value: Maximum allowed value (optional)

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    if not isinstance(quantity, (int, float, Decimal)):
        errors.append(f"Quantity must be a number, got {type(quantity).__name__}")
        return ValidationResult(is_valid=False, errors=errors, warnings=warnings)

    if quantity < min_value:
        errors.append(f"Quantity {quantity} is less than minimum {min_value}")

    if max_value is not None and quantity > max_value:
        errors.append(f"Quantity {quantity} exceeds maximum {max_value}")

    if quantity == 0:
        warnings.append("Quantity is zero")

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data={"quantity": quantity} if len(errors) == 0 else None,
    )


def validate_material_spec(material_spec: Dict) -> ValidationResult:
    """
    Validate material specification.

    Args:
        material_spec: Material specification

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    required_fields = ["material_grade", "specification"]
    for field in required_fields:
        if field not in material_spec:
            errors.append(f"Missing required field: {field}")

    # Validate material grade format
    if "material_grade" in material_spec:
        grade = material_spec["material_grade"]
        # Common aerospace material grade patterns
        patterns = [
            r"^[0-9]{4}$",  # 4-digit aluminum grades (e.g., 7075)
            r"^Ti-\d+$",  # Titanium grades (e.g., Ti-6Al-4V)
            r"^Inconel \d+$",  # Inconel grades
            r"^[A-Z]+\d+$",  # Steel grades (e.g., A286)
        ]

        matches = any(re.match(pattern, str(grade)) for pattern in patterns)
        if not matches:
            warnings.append(f"Material grade '{grade}' doesn't match common patterns")

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=material_spec if len(errors) == 0 else None,
    )


def validate_component_hierarchy(hierarchy: Dict) -> ValidationResult:
    """
    Validate component hierarchy structure.

    Args:
        hierarchy: Component hierarchy

    Returns:
        Validation result
    """
    errors = []
    warnings = []

    def validate_node(node: Dict, path: str = "") -> List[str]:
        """Recursively validate hierarchy node."""
        node_errors = []

        if "component_id" not in node:
            node_errors.append(f"Node at path '{path}': Missing 'component_id'")

        if "level" in node:
            level = node["level"]
            if not isinstance(level, int):
                node_errors.append(f"Node at path '{path}': Level must be integer")
            elif level < 0:
                node_errors.append(f"Node at path '{path}': Level cannot be negative")

        # Validate children recursively
        if "children" in node:
            children = node["children"]
            if not isinstance(children, list):
                node_errors.append(f"Node at path '{path}': Children must be a list")
            else:
                for i, child in enumerate(children):
                    child_path = f"{path}.children[{i}]"
                    if not isinstance(child, dict):
                        node_errors.append(
                            f"Child at path '{child_path}': Must be a dictionary"
                        )
                    else:
                        node_errors.extend(validate_node(child, child_path))

        return node_errors

    # Start validation from root
    errors.extend(validate_node(hierarchy, "root"))

    # Check for circular references (simplified check)
    visited = set()

    def check_circular(node: Dict, path: str = "") -> bool:
        """Check for circular references."""
        if "component_id" in node:
            comp_id = node["component_id"]
            if comp_id in visited:
                warnings.append(f"Possible circular reference at component '{comp_id}'")
                return True
            visited.add(comp_id)

        if "children" in node and isinstance(node["children"], list):
            for child in node["children"]:
                if isinstance(child, dict):
                    if check_circular(child, path):
                        return True

        return False

    check_circular(hierarchy)

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        data=hierarchy if len(errors) == 0 else None,
    )
