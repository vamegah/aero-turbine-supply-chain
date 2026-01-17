# src/agents/po_creator_agent.py
"""
Purchase Order Creator Agent combining multiple patterns.
Creates and manages purchase orders.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function

from ..data_models.po_model import (
    ApprovalWorkflow,
    ComplianceCheck,
    PaymentTerms,
    POItem,
    POStatus,
    PurchaseOrder,
    ShippingTerms,
)
from .base_agent import AgentConfig, BaseAgent

logger = logging.getLogger(__name__)


class POCreationStage(Enum):
    """Stages in purchase order creation workflow."""

    REQUIREMENT_VALIDATION = "requirement_validation"
    SUPPLIER_SELECTION = "supplier_selection"
    PRICE_NEGOTIATION = "price_negotiation"
    TERMS_DEFINITION = "terms_definition"
    DOCUMENT_GENERATION = "document_generation"
    COMPLIANCE_CHECK = "compliance_check"
    APPROVAL_WORKFLOW = "approval_workflow"
    FINALIZATION = "finalization"


@dataclass
class POCreationContext:
    """Context for purchase order creation."""

    requirements: Dict[str, Any] = field(default_factory=dict)
    selected_supplier: Optional[Dict[str, Any]] = None
    negotiated_prices: Dict[str, float] = field(default_factory=dict)
    defined_terms: Dict[str, Any] = field(default_factory=dict)
    generated_document: Optional[Dict[str, Any]] = None
    compliance_results: List[Dict[str, Any]] = field(default_factory=list)
    approval_status: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class POCreatorAgent(BaseAgent):
    """
    Purchase Order Creator Agent specialized in creating and managing purchase orders.
    Combines multiple patterns: Orchestration, Prompt Chaining, and Validation.
    """

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        kernel: Optional[Kernel] = None,
        po_database: Optional[Any] = None,
        approval_workflow: Optional[Any] = None,
        **kwargs,
    ):
        super().__init__(config, kernel, **kwargs)

        # Purchase order data source
        self.po_database = po_database
        self.approval_workflow = approval_workflow

        # PO templates and configurations
        self.po_templates = self._load_po_templates()
        self.term_templates = self._load_term_templates()
        self.compliance_rules = self._load_compliance_rules()

        # Sequential workflow for PO creation
        self.creation_stages = [
            POCreationStage.REQUIREMENT_VALIDATION,
            POCreationStage.SUPPLIER_SELECTION,
            POCreationStage.PRICE_NEGOTIATION,
            POCreationStage.TERMS_DEFINITION,
            POCreationStage.DOCUMENT_GENERATION,
            POCreationStage.COMPLIANCE_CHECK,
            POCreationStage.APPROVAL_WORKFLOW,
            POCreationStage.FINALIZATION,
        ]

        # Validators for different stages
        self.validators = self._setup_validators()

        # PO numbering system
        self.po_counter = 1000

        logger.info("POCreatorAgent initialized with multi-pattern workflow")

    def _load_po_templates(self) -> Dict[str, Any]:
        """Load purchase order templates for different categories."""
        return {
            "standard": {
                "sections": ["header", "items", "terms", "signatures"],
                "required_fields": ["po_number", "supplier", "items", "total_amount"],
                "approval_threshold": 50000,  # USD
                "auto_approve_below": 10000,
            },
            "critical_aerospace": {
                "sections": [
                    "header",
                    "items",
                    "specifications",
                    "quality_requirements",
                    "terms",
                    "compliance",
                    "signatures",
                ],
                "required_fields": [
                    "po_number",
                    "supplier",
                    "items",
                    "total_amount",
                    "quality_certifications",
                    "compliance_documents",
                ],
                "approval_threshold": 10000,
                "auto_approve_below": 0,  # Always require approval
            },
            "services": {
                "sections": [
                    "header",
                    "scope_of_work",
                    "deliverables",
                    "timeline",
                    "terms",
                    "signatures",
                ],
                "required_fields": [
                    "po_number",
                    "supplier",
                    "scope",
                    "deliverables",
                    "total_amount",
                ],
                "approval_threshold": 25000,
                "auto_approve_below": 5000,
            },
        }

    def _load_term_templates(self) -> Dict[str, Any]:
        """Load standard term templates."""
        return {
            "payment_terms_net30": PaymentTerms(
                terms="Net 30", days=30, discount_terms=None, late_fee_percent=1.5
            ),
            "payment_terms_2_10_net30": PaymentTerms(
                terms="2/10 Net 30",
                days=30,
                discount_terms={"discount_percent": 2, "discount_days": 10},
                late_fee_percent=1.5,
            ),
            "shipping_fob": ShippingTerms(
                incoterms="FOB",
                location="Supplier's Dock",
                insurance_required=True,
                insurance_by="Buyer",
            ),
            "shipping_cif": ShippingTerms(
                incoterms="CIF",
                location="Buyer's Port",
                insurance_required=True,
                insurance_by="Seller",
            ),
        }

    def _load_compliance_rules(self) -> List[Dict[str, Any]]:
        """Load compliance rules for purchase orders."""
        return [
            {
                "rule_id": "COMP-001",
                "description": "Requires AS9100 certification",
                "condition": "component_type == 'critical_aerospace'",
                "requirement": "supplier.certifications contains 'AS9100'",
                "severity": "high",
            },
            {
                "rule_id": "COMP-002",
                "description": "Requires export license verification (ITAR)",
                "condition": "item_category in ['defense', 'controlled_technology']",
                "requirement": "export_license_verified == true",
                "severity": "high",
            },
            {
                "rule_id": "COMP-003",
                "description": "Single-source purchases > $50k require justification",
                "condition": "total_amount > 50000 and is_single_source == true",
                "requirement": "single_source_justification provided",
                "severity": "medium",
            },
            {
                "rule_id": "COMP-004",
                "description": "All POs require valid supplier contract",
                "condition": "always",
                "requirement": "supplier_contract_valid == true",
                "severity": "high",
            },
            {
                "rule_id": "COMP-005",
                "description": "Environmental compliance for hazardous materials",
                "condition": "contains_hazardous_materials == true",
                "requirement": "msds_provided and environmental_compliance",
                "severity": "medium",
            },
        ]

    def _setup_validators(self) -> Dict[str, Any]:
        """Setup validators for different PO creation stages."""
        return {
            "requirement_validator": self._validate_requirements,
            "supplier_validator": self._validate_supplier,
            "price_validator": self._validate_prices,
            "terms_validator": self._validate_terms,
            "compliance_validator": self._validate_compliance,
            "document_validator": self._validate_document,
        }

    async def _validate_requirements(self, *args, **kwargs) -> Dict[str, Any]:
        """Compatibility wrapper for older validator naming.

        Calls the stage-based `_validate_requirements_stage` implementation.
        """
        return await self._validate_requirements_stage(*args, **kwargs)

    async def _validate_compliance(self, *args, **kwargs) -> Dict[str, Any]:
        """Compatibility wrapper for older validator naming.

        Calls the stage-based `_check_compliance_stage` implementation.
        """
        return await self._check_compliance_stage(*args, **kwargs)

    async def _execute_internal(self, task: str, **kwargs) -> Dict[str, Any]:
        """
        Execute purchase order creation tasks using combined patterns.

        Args:
            task: Purchase order task
            **kwargs: Additional parameters

        Returns:
            Purchase order operation result
        """
        if task.startswith("create_po"):
            return await self._create_purchase_order(**kwargs)
        elif task.startswith("update_po"):
            return await self._update_purchase_order(**kwargs)
        elif task.startswith("approve_po"):
            return await self._approve_purchase_order(**kwargs)
        elif task.startswith("validate_po"):
            return await self._validate_purchase_order(**kwargs)
        elif task.startswith("track_po"):
            return await self._track_purchase_order(**kwargs)
        elif task.startswith("cancel_po"):
            return await self._cancel_purchase_order(**kwargs)
        else:
            return await self._handle_custom_po_task(task, **kwargs)

    async def _create_purchase_order(self, **kwargs) -> Dict[str, Any]:
        """
        Create a purchase order using sequential workflow.

        Args:
            requirements: Purchase requirements
            supplier_data: Supplier information
            po_type: Type of purchase order
            auto_approve: Whether to auto-approve if possible

        Returns:
            Purchase order creation result
        """
        requirements = kwargs.get("requirements", {})
        po_type = kwargs.get("po_type", "standard")
        auto_approve = kwargs.get("auto_approve", False)

        if not requirements:
            return {"success": False, "error": "No requirements provided"}

        logger.info(f"Creating {po_type} purchase order")

        # Initialize creation context
        context = POCreationContext(requirements=requirements)

        # Execute sequential workflow
        stage_results = {}
        for stage in self.creation_stages:
            logger.debug(f"Executing PO creation stage: {stage.value}")

            try:
                result = await self._execute_stage(stage, context, **kwargs)
                stage_results[stage.value] = result

                # Update context with stage result
                await self._update_context(stage, result, context)

                # Check if stage failed
                if not result.get("success", True):
                    return {
                        "success": False,
                        "error": f"Stage {stage.value} failed",
                        "completed_stages": list(stage_results.keys()),
                        "stage_results": stage_results,
                    }

            except Exception as e:
                logger.error(f"Stage {stage.value} failed with exception: {e}")
                return {
                    "success": False,
                    "error": f"Stage {stage.value} failed with exception: {str(e)}",
                    "completed_stages": list(stage_results.keys()),
                    "stage_results": stage_results,
                }

        # Generate PO from context
        po = await self._generate_po_from_context(context, po_type, auto_approve)

        # Store PO if database is available
        if self.po_database:
            await self._store_purchase_order(po)

        try:
            # Safe conversion to dict
            po_dict = po.dict() if hasattr(po, "dict") and callable(po.dict) else po
            po_number = getattr(po, "po_number", "UNKNOWN")
            po_status = (
                getattr(po.status, "value", str(po.status))
                if hasattr(po, "status")
                else "unknown"
            )
            total_amount = getattr(po, "total_amount", 0)

            return {
                "success": True,
                "data": {
                    "purchase_order": po_dict,
                    "creation_stages": stage_results,
                    "po_number": po_number,
                    "status": po_status,
                    "total_amount": total_amount,
                },
                "metadata": {
                    "po_type": po_type,
                    "stages_completed": len(stage_results),
                    "auto_approved": po_status == "approved",
                },
            }
        except Exception as e:
            logger.error(f"Error formatting PO response: {e}")
            return {
                "success": True,
                "data": {"purchase_order": po},
                "metadata": {
                    "po_type": po_type,
                    "stages_completed": len(stage_results),
                },
            }

    async def _execute_stage(
        self, stage: POCreationStage, context: POCreationContext, **kwargs
    ) -> Dict[str, Any]:
        """Execute a specific stage in PO creation."""
        if stage == POCreationStage.REQUIREMENT_VALIDATION:
            return await self._validate_requirements_stage(context, **kwargs)
        elif stage == POCreationStage.SUPPLIER_SELECTION:
            return await self._select_supplier_stage(context, **kwargs)
        elif stage == POCreationStage.PRICE_NEGOTIATION:
            return await self._negotiate_prices_stage(context, **kwargs)
        elif stage == POCreationStage.TERMS_DEFINITION:
            return await self._define_terms_stage(context, **kwargs)
        elif stage == POCreationStage.DOCUMENT_GENERATION:
            return await self._generate_document_stage(context, **kwargs)
        elif stage == POCreationStage.COMPLIANCE_CHECK:
            return await self._check_compliance_stage(context, **kwargs)
        elif stage == POCreationStage.APPROVAL_WORKFLOW:
            return await self._process_approval_stage(context, **kwargs)
        elif stage == POCreationStage.FINALIZATION:
            return await self._finalize_po_stage(context, **kwargs)
        else:
            return {"success": False, "error": f"Unknown stage: {stage}"}

    async def _validate_requirements_stage(
        self, context: POCreationContext, **kwargs
    ) -> Dict[str, Any]:
        """Validate purchase requirements."""
        requirements = context.requirements

        # Validate required fields
        required_fields = ["items", "delivery_date", "budget_approval"]
        missing_fields = [
            req_field for req_field in required_fields if req_field not in requirements
        ]

        if missing_fields:
            context.errors.append(
                f"Missing required fields: {', '.join(missing_fields)}"
            )
            return {
                "success": False,
                "error": f"Missing required fields: {missing_fields}",
                "missing_fields": missing_fields,
            }

        # Validate items
        items = requirements.get("items", [])
        if not items:
            context.errors.append("No items specified in requirements")
            return {"success": False, "error": "No items specified"}

        # Validate each item
        validated_items = []
        for item in items:
            validation_result = await self._validate_item_requirements(item)
            if validation_result.get("valid"):
                validated_items.append(item)
            else:
                context.errors.append(
                    f"Item validation failed: {validation_result.get('error')}"
                )

        if len(validated_items) != len(items):
            return {
                "success": False,
                "error": f"{len(items) - len(validated_items)} items failed validation",
                "validated_items": validated_items,
            }

        # Check budget approval
        budget_approved = requirements.get("budget_approval", False)
        if not budget_approved:
            context.warnings.append("Budget not formally approved")

        return {
            "success": True,
            "validated_items": validated_items,
            "total_items": len(validated_items),
            "budget_approved": budget_approved,
            "validation_summary": "Requirements validated successfully",
        }

    async def _select_supplier_stage(
        self, context: POCreationContext, **kwargs
    ) -> Dict[str, Any]:
        """Select supplier for the purchase."""
        supplier_data = kwargs.get("supplier_data")

        if not supplier_data:
            # If no supplier provided, we would typically query supplier database
            # or use supplier analyzer agent
            return {
                "success": False,
                "error": "No supplier data provided",
            }

        # Validate supplier
        validation_result = await self._validate_supplier(
            supplier_data, context.requirements
        )

        if not validation_result.get("valid"):
            context.errors.append(
                f"Supplier validation failed: {validation_result.get('error')}"
            )
            return {
                "success": False,
                "error": validation_result.get("error"),
                "validation_details": validation_result,
            }

        context.selected_supplier = supplier_data

        return {
            "success": True,
            "supplier": supplier_data.get("name"),
            "supplier_id": supplier_data.get("id"),
            "validation_result": validation_result,
            "selection_reason": "Provided in request",
        }

    async def _negotiate_prices_stage(
        self, context: POCreationContext, **kwargs
    ) -> Dict[str, Any]:
        """Negotiate prices with supplier."""
        requirements = context.requirements
        supplier = context.selected_supplier

        if not supplier:
            context.errors.append("No supplier selected for price negotiation")
            return {"success": False, "error": "No supplier selected"}

        items = requirements.get("items", [])
        negotiated_prices = {}

        for item in items:
            item_id = item.get("id")
            requested_quantity = item.get("quantity", 1)

            # Get base price from supplier catalog or previous orders
            base_price = await self._get_base_price(item_id, supplier)

            # Apply quantity discounts
            negotiated_price = await self._apply_quantity_discounts(
                base_price, requested_quantity, supplier
            )

            # Apply any special pricing agreements
            negotiated_price = await self._apply_special_pricing(
                negotiated_price, item_id, supplier
            )

            # Calculate discount safely
            discount_applied = (
                base_price - negotiated_price if base_price > negotiated_price else 0
            )
            discount_percentage = 0
            if base_price > 0:
                discount_percentage = (
                    (discount_applied / base_price * 100) if discount_applied > 0 else 0
                )

            negotiated_prices[item_id] = {
                "unit_price": negotiated_price,
                "total_price": negotiated_price * requested_quantity,
                "base_price": base_price,
                "discount_applied": discount_applied,
                "discount_percentage": round(discount_percentage, 2),
            }

        context.negotiated_prices = negotiated_prices

        # Validate negotiated prices
        validation_result = await self._validate_prices(negotiated_prices, requirements)

        if not validation_result.get("valid"):
            context.errors.append(
                f"Price validation failed: {validation_result.get('error')}"
            )
            return {
                "success": False,
                "error": validation_result.get("error"),
                "negotiated_prices": negotiated_prices,
                "validation_details": validation_result,
            }

        return {
            "success": True,
            "negotiated_prices": negotiated_prices,
            "total_amount": sum(p["total_price"] for p in negotiated_prices.values()),
            "average_discount": (
                sum(p["discount_percentage"] for p in negotiated_prices.values())
                / len(negotiated_prices)
                if negotiated_prices
                else 0
            ),
        }

    async def _define_terms_stage(
        self, context: POCreationContext, **kwargs
    ) -> Dict[str, Any]:
        """Define terms and conditions."""
        requirements = context.requirements
        supplier = context.selected_supplier

        if not supplier:
            context.errors.append("No supplier selected for terms definition")
            return {"success": False, "error": "No supplier selected"}

        # Determine payment terms
        payment_terms = await self._determine_payment_terms(requirements, supplier)

        # Determine shipping terms
        shipping_terms = await self._determine_shipping_terms(requirements, supplier)

        # Determine delivery terms
        delivery_terms = await self._determine_delivery_terms(requirements)

        # Determine quality requirements
        quality_terms = await self._determine_quality_terms(requirements)

        # Determine warranty terms
        warranty_terms = await self._determine_warranty_terms(requirements, supplier)

        terms = {
            "payment": payment_terms,
            "shipping": shipping_terms,
            "delivery": delivery_terms,
            "quality": quality_terms,
            "warranty": warranty_terms,
            "penalties": await self._determine_penalty_terms(requirements),
            "termination": await self._determine_termination_terms(),
        }

        context.defined_terms = terms

        # Validate terms
        validation_result = await self._validate_terms(terms, requirements)

        if not validation_result.get("valid"):
            context.warnings.append(
                f"Terms validation warnings: {validation_result.get('warnings', [])}"
            )

        return {
            "success": True,
            "defined_terms": terms,
            "validation_result": validation_result,
        }

    async def _generate_document_stage(
        self, context: POCreationContext, **kwargs
    ) -> Dict[str, Any]:
        """Generate purchase order document."""
        requirements = context.requirements
        supplier = context.selected_supplier
        prices = context.negotiated_prices
        terms = context.defined_terms

        if not all([supplier, prices, terms]):
            context.errors.append("Missing data for document generation")
            return {
                "success": False,
                "error": "Missing required data for document generation",
            }

        # Generate PO number
        po_number = await self._generate_po_number()

        # Prepare items for PO
        po_items = []
        for item in requirements.get("items", []):
            item_id = item.get("id")
            if item_id in prices:
                po_item = POItem(
                    item_id=item_id,
                    description=item.get("description", f"Item {item_id}"),
                    quantity=item.get("quantity", 1),
                    unit_price=prices[item_id]["unit_price"],
                    unit_of_measure=item.get("unit_of_measure", "each"),
                    total_price=prices[item_id]["total_price"],
                    delivery_date=item.get("delivery_date"),
                    specifications=item.get("specifications", {}),
                )
                po_items.append(po_item)

        # Calculate totals
        subtotal = sum(item.total_price for item in po_items)
        tax_rate = requirements.get("tax_rate", 0.0)
        tax_amount = subtotal * tax_rate
        shipping_cost = requirements.get("shipping_cost", 0.0)
        total_amount = subtotal + tax_amount + shipping_cost

        # Create document structure
        document = {
            "po_number": po_number,
            "issue_date": datetime.now().isoformat(),
            "supplier": {
                "name": supplier.get("name"),
                "address": supplier.get("address", {}),
                "contact": supplier.get("contact", {}),
                "tax_id": supplier.get("tax_id"),
            },
            "buyer": {
                "company": "AeroTurbine Solutions",
                "address": kwargs.get("buyer_address", {}),
                "contact": kwargs.get("buyer_contact", {}),
                "department": requirements.get("department", "Procurement"),
            },
            "items": [item.dict() for item in po_items],
            "financials": {
                "subtotal": subtotal,
                "tax_rate": tax_rate,
                "tax_amount": tax_amount,
                "shipping_cost": shipping_cost,
                "total_amount": total_amount,
                "currency": requirements.get("currency", "USD"),
            },
            "terms": terms,
            "special_instructions": requirements.get("special_instructions", ""),
            "attachments": requirements.get("attachments", []),
        }

        context.generated_document = document

        # Validate document
        validation_result = await self._validate_document(document)

        if not validation_result.get("valid"):
            context.errors.append(
                f"Document validation failed: {validation_result.get('error')}"
            )
            return {
                "success": False,
                "error": validation_result.get("error"),
                "document": document,
                "validation_details": validation_result,
            }

        return {
            "success": True,
            "document": document,
            "po_number": po_number,
            "total_amount": total_amount,
            "validation_result": validation_result,
        }

    async def _check_compliance_stage(
        self, context: POCreationContext, **kwargs
    ) -> Dict[str, Any]:
        """Check compliance with rules and regulations."""
        document = context.generated_document

        if not document:
            context.errors.append("No document generated for compliance check")
            return {"success": False, "error": "No document generated"}

        # Run compliance checks
        compliance_results = []
        all_passed = True

        for rule in self.compliance_rules:
            check_result = await self._check_compliance_rule(rule, document, context)
            compliance_results.append(check_result)

            if check_result.get("passed") is False and rule.get("severity") == "high":
                all_passed = False
                context.errors.append(
                    f"High severity compliance failure: {rule.get('description')}"
                )
            elif check_result.get("passed") is False:
                context.warnings.append(
                    f"Compliance warning: {rule.get('description')}"
                )

        context.compliance_results = compliance_results

        if not all_passed:
            return {
                "success": False,
                "error": "High severity compliance failures detected",
                "compliance_results": compliance_results,
                "failed_rules": [
                    r
                    for r in compliance_results
                    if r.get("passed") is False and r.get("severity") == "high"
                ],
            }

        return {
            "success": True,
            "compliance_results": compliance_results,
            "all_passed": all_passed,
            "passed_rules": len([r for r in compliance_results if r.get("passed")]),
            "failed_rules": len(
                [r for r in compliance_results if r.get("passed") is False]
            ),
            "warnings": len(
                [
                    r
                    for r in compliance_results
                    if r.get("passed") is False and r.get("severity") != "high"
                ]
            ),
        }

    async def _process_approval_stage(
        self, context: POCreationContext, **kwargs
    ) -> Dict[str, Any]:
        """Process approval workflow."""
        document = context.generated_document
        auto_approve = kwargs.get("auto_approve", False)

        if not document:
            context.errors.append("No document for approval")
            return {"success": False, "error": "No document generated"}

        # Validate document structure
        if not isinstance(document, dict):
            context.errors.append("Document is not a dictionary")
            return {"success": False, "error": "Invalid document structure"}

        # Check required fields with defaults
        financials = document.get("financials", {})
        if not isinstance(financials, dict):
            financials = {}

        total_amount = financials.get("total_amount", 0)
        po_type = kwargs.get("po_type", "standard")

        # Check if auto-approval applies
        template = self.po_templates.get(po_type, {})
        auto_approve_threshold = template.get("auto_approve_below", 0)

        if auto_approve and total_amount <= auto_approve_threshold:
            approval_status = {
                "status": "auto_approved",
                "approved": True,
                "approver": "system",
                "approval_date": datetime.now().isoformat(),
                "comments": "Auto-approved based on amount threshold",
            }
        else:
            # Process through approval workflow
            if self.approval_workflow:
                approval_result = await self.approval_workflow.process(
                    document=document,
                    amount=total_amount,
                    po_type=po_type,
                    requester=kwargs.get("requester", "system"),
                )
                approval_status = approval_result
            else:
                # Mock approval for development
                approval_status = {
                    "status": "approved",
                    "approved": True,
                    "approver": "mock_approver",
                    "approval_date": datetime.now().isoformat(),
                    "comments": "Mock approval for development",
                }

        context.approval_status = approval_status

        if not approval_status.get("approved"):
            context.errors.append(f"PO not approved: {approval_status.get('comments')}")
            return {
                "success": False,
                "error": "Purchase order not approved",
                "approval_status": approval_status,
            }

        return {
            "success": True,
            "approval_status": approval_status,
            "auto_approved": approval_status.get("status") == "auto_approved",
        }

    async def _finalize_po_stage(
        self, context: POCreationContext, **kwargs
    ) -> Dict[str, Any]:
        """Finalize purchase order creation."""
        # All stages completed successfully
        # Generate final PO object
        return {
            "success": True,
            "stage": "finalization",
            "message": "All PO creation stages completed successfully",
            "summary": {
                "requirements_validated": bool(context.requirements),
                "supplier_selected": bool(context.selected_supplier),
                "prices_negotiated": bool(context.negotiated_prices),
                "terms_defined": bool(context.defined_terms),
                "document_generated": bool(context.generated_document),
                "compliance_checked": bool(context.compliance_results),
                "approval_processed": bool(context.approval_status),
                "errors": len(context.errors),
                "warnings": len(context.warnings),
            },
        }

    async def _update_context(
        self, stage: POCreationStage, result: Dict[str, Any], context: POCreationContext
    ):
        """Update creation context with stage results."""
        if not result.get("success", True):
            return

        if stage == POCreationStage.SUPPLIER_SELECTION:
            if result.get("supplier"):
                context.selected_supplier = {
                    "name": result["supplier"],
                    "id": result.get("supplier_id"),
                }
        elif stage == POCreationStage.PRICE_NEGOTIATION:
            context.negotiated_prices = result.get("negotiated_prices", {})
        elif stage == POCreationStage.TERMS_DEFINITION:
            context.defined_terms = result.get("defined_terms", {})
        elif stage == POCreationStage.DOCUMENT_GENERATION:
            context.generated_document = result.get("document")
        elif stage == POCreationStage.COMPLIANCE_CHECK:
            context.compliance_results = result.get("compliance_results", [])
        elif stage == POCreationStage.APPROVAL_WORKFLOW:
            context.approval_status = result.get("approval_status", {})

    async def _generate_po_from_context(
        self, context: POCreationContext, po_type: str, auto_approved: bool
    ) -> PurchaseOrder:
        """Generate PurchaseOrder object from creation context."""
        document = context.generated_document

        if not document:
            logger.error("No document generated in context - cannot create PO")
            raise ValueError("No document generated in context")

        # Validate required document sections
        required_sections = [
            "po_number",
            "issue_date",
            "supplier",
            "buyer",
            "items",
            "financials",
        ]
        missing_sections = [s for s in required_sections if s not in document]
        if missing_sections:
            logger.error(f"Document missing required sections: {missing_sections}")
            raise ValueError(f"Document missing required sections: {missing_sections}")

        # Determine status based on approval status AND compliance results
        compliance_passed = (
            all(r.get("passed", False) for r in context.compliance_results)
            if context.compliance_results
            else False
        )
        if auto_approved and compliance_passed:
            status = POStatus.APPROVED
        elif context.approval_status.get("approved") and compliance_passed:
            status = POStatus.APPROVED
        else:
            status = POStatus.PENDING

        # Create compliance check results
        compliance_checks = []
        for result in context.compliance_results:
            check = ComplianceCheck(
                rule_id=result.get("rule_id"),
                description=result.get("description"),
                passed=result.get("passed", False),
                severity=result.get("severity", "medium"),
                details=result.get("details", {}),
            )
            compliance_checks.append(check)

        # Create approval workflow
        approval_workflow = ApprovalWorkflow(
            status=status,
            approver=context.approval_status.get("approver"),
            approval_date=context.approval_status.get("approval_date"),
            comments=context.approval_status.get("comments"),
            steps_completed=len(self.creation_stages),
        )

        # Create purchase order
        po = PurchaseOrder(
            po_number=document["po_number"],
            issue_date=document["issue_date"],
            supplier_info=document["supplier"],
            buyer_info=document["buyer"],
            items=[POItem(**item) for item in document["items"]],
            financials=document["financials"],
            terms=document["terms"],
            status=status,
            po_type=po_type,
            compliance_checks=compliance_checks,
            approval_workflow=approval_workflow,
            special_instructions=document.get("special_instructions", ""),
            attachments=document.get("attachments", []),
            metadata={
                "created_by": self.config.name,
                "creation_date": datetime.now().isoformat(),
                "errors": context.errors,
                "warnings": context.warnings,
                "stages_completed": len(self.creation_stages),
            },
        )

        return po

    # Validation methods
    async def _validate_item_requirements(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Validate individual item requirements."""
        required_fields = ["id", "description", "quantity"]
        missing_fields = [
            req_field for req_field in required_fields if req_field not in item
        ]

        if missing_fields:
            return {
                "valid": False,
                "error": f"Missing fields: {missing_fields}",
                "missing_fields": missing_fields,
            }

        # Validate quantity
        quantity = item.get("quantity", 0)
        if quantity <= 0:
            return {
                "valid": False,
                "error": f"Invalid quantity: {quantity}",
                "field": "quantity",
            }

        # Validate delivery date if provided
        delivery_date = item.get("delivery_date")
        if delivery_date:
            try:
                delivery = datetime.fromisoformat(delivery_date.replace("Z", "+00:00"))
                if delivery < datetime.now():
                    return {
                        "valid": False,
                        "error": f"Delivery date in past: {delivery_date}",
                        "field": "delivery_date",
                    }
            except ValueError:
                return {
                    "valid": False,
                    "error": f"Invalid date format: {delivery_date}",
                    "field": "delivery_date",
                }

        return {
            "valid": True,
            "item_id": item["id"],
            "validation_details": "Item requirements validated",
        }

    async def _validate_supplier(
        self, supplier_data: Dict[str, Any], requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate supplier for purchase."""
        required_fields = ["id", "name", "contact"]

        # Check for minimum required fields
        if not isinstance(supplier_data, dict):
            return {"valid": False, "error": "Supplier data is not a dictionary"}
        missing_fields = [
            req_field for req_field in required_fields if req_field not in supplier_data
        ]

        if missing_fields:
            return {
                "valid": False,
                "error": f"Missing supplier fields: {missing_fields}",
                "missing_fields": missing_fields,
            }

        # Check if supplier is approved
        if not supplier_data.get("approved", True):
            return {
                "valid": False,
                "error": "Supplier not approved for purchases",
                "field": "approved",
            }

        # Check certifications for critical items
        if requirements.get("component_type") == "critical_aerospace":
            certifications = supplier_data.get("certifications", [])
            if "AS9100" not in certifications:
                return {
                    "valid": False,
                    "error": "Supplier lacks AS9100 certification",
                    "field": "certifications",
                }

        return {
            "valid": True,
            "supplier_id": supplier_data["id"],
            "supplier_name": supplier_data["name"],
            "validation_details": "Supplier validated",
        }

    async def _validate_prices(
        self, prices: Dict[str, Any], requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate negotiated prices."""
        if not prices:
            return {"valid": False, "error": "No prices negotiated"}

        # Check against budget
        budget = requirements.get("budget", float("inf"))
        total_amount = sum(p["total_price"] for p in prices.values())

        if total_amount > budget:
            return {
                "valid": False,
                "error": f"Total amount {total_amount} exceeds budget {budget}",
                "total_amount": total_amount,
                "budget": budget,
            }

        # Check for negative prices
        negative_prices = [
            item_id
            for item_id, price_data in prices.items()
            if price_data["unit_price"] < 0
        ]
        if negative_prices:
            return {
                "valid": False,
                "error": f"Negative prices for items: {negative_prices}",
                "negative_price_items": negative_prices,
            }

        return {
            "valid": True,
            "total_amount": total_amount,
            "within_budget": total_amount <= budget,
            "budget_remaining": (
                budget - total_amount if budget != float("inf") else None
            ),
        }

    async def _validate_terms(
        self, terms: Dict[str, Any], requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate defined terms."""
        warnings = []

        # Check payment terms
        payment_terms = terms.get("payment", {})
        if payment_terms.get("days", 0) > 90:
            warnings.append("Payment terms exceed 90 days")

        # Check delivery terms for critical items
        if requirements.get("urgency") == "high":
            delivery_terms = terms.get("delivery", {})
            if delivery_terms.get("lead_time_days", 0) > 30:
                warnings.append("Long lead time for urgent requirement")

        return {"valid": True, "warnings": warnings, "has_warnings": len(warnings) > 0}

    async def _validate_document(self, document: Dict[str, Any]) -> Dict[str, Any]:
        """Validate PO document."""
        required_sections = ["po_number", "supplier", "buyer", "items", "financials"]
        missing_sections = [
            section for section in required_sections if section not in document
        ]

        if missing_sections:
            return {
                "valid": False,
                "error": f"Missing document sections: {missing_sections}",
                "missing_sections": missing_sections,
            }

        # Check financial calculations
        financials = document.get("financials", {})
        items = document.get("items", [])

        calculated_subtotal = sum(item.get("total_price", 0) for item in items)
        document_subtotal = financials.get("subtotal", 0)

        if abs(calculated_subtotal - document_subtotal) > 0.01:
            return {
                "valid": False,
                "error": "Subtotal mismatch",
                "calculated_subtotal": calculated_subtotal,
                "document_subtotal": document_subtotal,
            }

        return {
            "valid": True,
            "document_sections_present": len(required_sections) - len(missing_sections),
            "financials_correct": True,
        }

    async def _check_compliance_rule(
        self, rule: Dict[str, Any], document: Dict[str, Any], context: POCreationContext
    ) -> Dict[str, Any]:
        """Check compliance with a specific rule."""
        rule_id = rule.get("rule_id", "unknown")
        description = rule.get("description", "")
        severity = rule.get("severity", "medium")

        # Check rule conditions
        condition = rule.get("condition", "always")

        # Evaluate basic conditions
        passed = False
        details = {"checked": True}

        try:
            if condition == "always":
                # For always conditions, check supplier contract validity
                supplier = document.get("supplier", {})
                passed = supplier.get("contract_valid", False)
                details["result"] = "supplier_contract_checked"
            elif "critical_aerospace" in condition:
                # Check for aerospace certifications
                supplier = document.get("supplier", {})
                certifications = supplier.get("certifications", [])
                passed = "AS9100" in certifications
                details["result"] = "aerospace_cert_checked"
            elif "hazardous" in condition:
                # Check for MSDS and environmental compliance
                items = document.get("items", [])
                has_hazmat = any(
                    item.get("contains_hazardous_materials", False) for item in items
                )
                if has_hazmat:
                    passed = document.get("msds_provided", False) and document.get(
                        "environmental_compliance", False
                    )
                else:
                    passed = True
                details["result"] = "hazmat_checked"
            else:
                passed = True
                details["result"] = "condition_not_evaluated"
        except Exception as e:
            logger.warning(f"Compliance check failed for rule {rule_id}: {e}")
            passed = False
            details["error"] = str(e)

        return {
            "rule_id": rule_id,
            "description": description,
            "passed": passed,
            "severity": severity,
            "details": details,
        }

    # Helper methods for price negotiation
    async def _get_base_price(self, item_id: str, supplier: Dict[str, Any]) -> float:
        """Get base price for an item from supplier."""
        # Mock implementation
        # In production, this would query supplier catalog or historical data
        import random

        return random.uniform(100, 1000)

    async def _apply_quantity_discounts(
        self, base_price: float, quantity: int, supplier: Dict[str, Any]
    ) -> float:
        """Apply quantity discounts to base price."""
        discount_tiers = supplier.get(
            "discount_tiers",
            [
                {"min_quantity": 100, "discount": 0.05},
                {"min_quantity": 500, "discount": 0.10},
                {"min_quantity": 1000, "discount": 0.15},
            ],
        )

        applicable_discount = 0
        for tier in sorted(
            discount_tiers, key=lambda x: x["min_quantity"], reverse=True
        ):
            if quantity >= tier["min_quantity"]:
                applicable_discount = tier["discount"]
                break

        return base_price * (1 - applicable_discount)

    async def _apply_special_pricing(
        self, price: float, item_id: str, supplier: Dict[str, Any]
    ) -> float:
        """Apply special pricing agreements."""
        # Check for contract pricing
        contract_pricing = supplier.get("contract_pricing", {})
        if item_id in contract_pricing:
            return contract_pricing[item_id]

        return price

    # Helper methods for terms definition
    async def _determine_payment_terms(
        self, requirements: Dict[str, Any], supplier: Dict[str, Any]
    ) -> PaymentTerms:
        """Determine payment terms."""
        # Use supplier's preferred terms or default
        supplier_terms = supplier.get("preferred_payment_terms", "Net 30")

        if supplier_terms in self.term_templates:
            return self.term_templates[supplier_terms]
        else:
            # Default terms
            return PaymentTerms(
                terms="Net 30", days=30, discount_terms=None, late_fee_percent=1.5
            )

    async def _determine_shipping_terms(
        self, requirements: Dict[str, Any], supplier: Dict[str, Any]
    ) -> ShippingTerms:
        """Determine shipping terms."""
        # Based on item type and locations
        item_type = requirements.get("item_type", "standard")

        if item_type == "hazardous":
            return ShippingTerms(
                incoterms="CIF",
                location="Buyer's Port",
                insurance_required=True,
                insurance_by="Seller",
            )
        else:
            # Default shipping terms
            return ShippingTerms(
                incoterms="FOB",
                location="Supplier's Dock",
                insurance_required=True,
                insurance_by="Buyer",
            )

    async def _determine_delivery_terms(
        self, requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Determine delivery terms."""
        urgency = requirements.get("urgency", "standard")

        if urgency == "expedited":
            return {
                "lead_time_days": 7,
                "delivery_method": "expedited",
                "partial_shipments_allowed": False,
                "penalty_for_late_delivery": True,
            }
        else:
            return {
                "lead_time_days": 30,
                "delivery_method": "standard",
                "partial_shipments_allowed": True,
                "penalty_for_late_delivery": False,
            }

    async def _determine_quality_terms(
        self, requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Determine quality requirements."""
        component_type = requirements.get("component_type", "standard")

        if component_type == "critical_aerospace":
            return {
                "inspection_required": True,
                "inspection_level": "100%",
                "certificates_required": ["CofC", "material_certification"],
                "quality_standards": ["AS9100", "NADCAP"],
                "defect_allowance": 0,
            }
        else:
            return {
                "inspection_required": True,
                "inspection_level": "AQL",
                "certificates_required": ["CofC"],
                "quality_standards": ["ISO9001"],
                "defect_allowance": 0.01,
            }

    async def _determine_warranty_terms(
        self, requirements: Dict[str, Any], supplier: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Determine warranty terms."""
        standard_warranty = supplier.get(
            "standard_warranty",
            {
                "duration_months": 12,
                "coverage": "defects_in_material_and_workmanship",
                "exclusions": ["normal_wear_and_tear", "improper_use"],
            },
        )

        return standard_warranty

    async def _determine_penalty_terms(
        self, requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Determine penalty terms for non-compliance."""
        return {
            "late_delivery_penalty": 0.01,  # 1% per day
            "quality_issue_penalty": 0.05,  # 5% for quality issues
            "max_penalty": 0.20,  # 20% maximum penalty
        }

    async def _determine_termination_terms(self) -> Dict[str, Any]:
        """Determine termination terms."""
        return {
            "termination_for_convenience": True,
            "notice_period_days": 30,
            "termination_penalty": "actual_costs_incurred",
        }

    async def _generate_po_number(self) -> str:
        """Generate unique PO number."""
        self.po_counter += 1
        year = datetime.now().year
        return f"PO-{year}-{self.po_counter:06d}"

    async def _store_purchase_order(self, po: PurchaseOrder):
        """Store purchase order in database."""
        # Mock implementation
        logger.info(f"Storing PO {po.po_number} in database")
        # In production, this would save to database

    # Other PO operations
    async def _update_purchase_order(self, **kwargs) -> Dict[str, Any]:
        """Update an existing purchase order."""
        po_number = kwargs.get("po_number")
        updates = kwargs.get("updates", {})

        if not po_number:
            return {"success": False, "error": "No PO number provided"}

        # Validate updates
        validation_result = await self._validate_po_updates(updates)
        if not validation_result.get("valid"):
            return {
                "success": False,
                "error": f"Update validation failed: {validation_result.get('error')}",
                "validation_details": validation_result,
            }

        # Process update
        # In production, this would update the database

        return {
            "success": True,
            "po_number": po_number,
            "updates_applied": updates,
            "update_timestamp": datetime.now().isoformat(),
            "updated_by": self.config.name,
        }

    async def _validate_po_updates(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Validate PO updates."""
        disallowed_fields = ["po_number", "status", "financials.total_amount"]

        # Check for disallowed fields
        for dis_field in disallowed_fields:
            if dis_field in updates:
                return {
                    "valid": False,
                    "error": f"Cannot update field: {dis_field}",
                    "disallowed_field": dis_field,
                }

        return {"valid": True, "allowed_fields_updated": list(updates.keys())}

    async def _approve_purchase_order(self, **kwargs) -> Dict[str, Any]:
        """Approve a purchase order."""
        po_number = kwargs.get("po_number")
        approver = kwargs.get("approver", "system")
        comments = kwargs.get("comments", "")

        if not po_number:
            return {"success": False, "error": "No PO number provided"}

        # In production, this would update PO status in database
        logger.info(f"PO {po_number} approved by {approver}")

        return {
            "success": True,
            "po_number": po_number,
            "approved_by": approver,
            "approval_date": datetime.now().isoformat(),
            "comments": comments,
            "new_status": "approved",
        }

    async def _validate_purchase_order(self, **kwargs) -> Dict[str, Any]:
        """Validate an existing purchase order."""
        po_data = kwargs.get("po_data")

        if not po_data:
            return {"success": False, "error": "No PO data provided"}

        # Run validation checks
        validation_checks = []

        # Check required fields
        required_fields = [
            "po_number",
            "supplier_info",
            "buyer_info",
            "items",
            "financials",
        ]
        for req_field in required_fields:
            if req_field in po_data:
                validation_checks.append({"check": f"has_{req_field}", "passed": True})
            else:
                validation_checks.append(
                    {
                        "check": f"has_{req_field}",
                        "passed": False,
                        "error": f"Missing {req_field}",
                    }
                )

        # Check financial calculations
        items = po_data.get("items", [])
        financials = po_data.get("financials", {})

        calculated_subtotal = sum(item.get("total_price", 0) for item in items)
        document_subtotal = financials.get("subtotal", 0)

        financials_correct = abs(calculated_subtotal - document_subtotal) <= 0.01
        validation_checks.append(
            {
                "check": "financials_correct",
                "passed": financials_correct,
                "calculated_subtotal": calculated_subtotal,
                "document_subtotal": document_subtotal,
            }
        )

        # Check status
        status = po_data.get("status")
        valid_status = status in [
            "draft",
            "pending",
            "approved",
            "rejected",
            "cancelled",
        ]
        validation_checks.append(
            {"check": "valid_status", "passed": valid_status, "current_status": status}
        )

        # Determine overall validation result
        all_passed = all(check.get("passed", False) for check in validation_checks)

        return {
            "success": True,
            "valid": all_passed,
            "validation_checks": validation_checks,
            "passed_checks": sum(
                1 for check in validation_checks if check.get("passed")
            ),
            "failed_checks": sum(
                1 for check in validation_checks if not check.get("passed")
            ),
            "po_number": po_data.get("po_number", "unknown"),
        }

    async def _track_purchase_order(self, **kwargs) -> Dict[str, Any]:
        """Track purchase order status and delivery."""
        po_number = kwargs.get("po_number")

        if not po_number:
            return {"success": False, "error": "No PO number provided"}

        # Mock tracking information
        # In production, this would query tracking systems

        tracking_info = {
            "po_number": po_number,
            "status": "in_transit",
            "estimated_delivery": (datetime.now() + timedelta(days=7)).isoformat(),
            "current_location": "Distribution Center",
            "carrier": "UPS",
            "tracking_number": f"TRK-{po_number}",
            "last_update": datetime.now().isoformat(),
            "milestones": [
                {
                    "date": (datetime.now() - timedelta(days=2)).isoformat(),
                    "event": "Order processed",
                },
                {
                    "date": (datetime.now() - timedelta(days=1)).isoformat(),
                    "event": "Shipped from supplier",
                },
                {"date": datetime.now().isoformat(), "event": "In transit"},
            ],
        }

        return {
            "success": True,
            "data": tracking_info,
            "metadata": {
                "po_number": po_number,
                "tracked_at": datetime.now().isoformat(),
            },
        }

    async def _cancel_purchase_order(self, **kwargs) -> Dict[str, Any]:
        """Cancel a purchase order."""
        po_number = kwargs.get("po_number")
        reason = kwargs.get("reason", "No reason provided")

        if not po_number:
            return {"success": False, "error": "No PO number provided"}

        # Check if cancellation is allowed
        cancellation_allowed = await self._check_cancellation_allowed(po_number)

        if not cancellation_allowed:
            return {
                "success": False,
                "error": "Cancellation not allowed: order shipped/fulfilled",
                "po_number": po_number,
            }

        # Process cancellation
        # In production, this would update PO status and notify stakeholders

        return {
            "success": True,
            "po_number": po_number,
            "cancelled": True,
            "cancellation_date": datetime.now().isoformat(),
            "cancelled_by": self.config.name,
            "reason": reason,
            "new_status": "cancelled",
        }

    async def _check_cancellation_allowed(self, po_number: str) -> bool:
        """Check if PO cancellation is allowed."""
        # Mock implementation
        # In production, this would check order status
        return True

    async def _handle_custom_po_task(self, task: str, **kwargs) -> Dict[str, Any]:
        """Handle custom purchase order tasks."""
        # Use Semantic Kernel for custom tasks
        try:
            # Create a function for this specific task
            @kernel_function(
                name=task, description=f"Custom purchase order task: {task}"
            )
            async def custom_po_function(input: str) -> str:
                return f"Executed custom PO task: {task} with input: {input}"

            # Add to kernel and execute
            self.kernel.add_function(
                plugin_name="po_custom_tasks", function=custom_po_function
            )

            result = await custom_po_function(kwargs.get("input", ""))

            return {"success": True, "task": task, "result": result}

        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to execute custom PO task: {str(e)}",
            }

    async def get_po_statistics(self) -> Dict[str, Any]:
        """Get PO creation statistics."""
        # Mock statistics
        # In production, this would query database

        return {
            "total_pos_created": self.po_counter - 1000,
            "average_processing_time_hours": 2.5,
            "approval_rate": 0.95,
            "average_po_value": 50000,
            "most_common_po_type": "standard",
            "busiest_day": "Monday",
        }
