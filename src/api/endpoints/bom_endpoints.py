"""
BOM (Bill of Materials) endpoints
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from ...agents.base_agent import AgentConfig
from ...agents.bom_generator_agent import BOMGeneratorAgent
from ...data_models.bom_model import BOM
from ..middleware.authentication import AuthenticationMiddleware

logger = logging.getLogger(__name__)
router = APIRouter()


# Pydantic Models
class BOMGenerateRequest(BaseModel):
    """Request for generating BOM"""

    product_name: str = Field(..., description="Name of the product")
    product_type: str = Field(
        ..., description="Type of product (e.g., turbine, blade, housing)"
    )
    specifications: Dict[str, Any] = Field(..., description="Product specifications")
    quantity: int = Field(default=1, ge=1, description="Quantity to produce")
    include_subassemblies: bool = Field(
        default=True, description="Include subassembly breakdown"
    )
    industry_standards: List[str] = Field(
        default_factory=lambda: ["AS9100", "ISO9001"],
        description="Industry standards to comply with",
    )


class BOMValidateRequest(BaseModel):
    """Request for validating BOM"""

    bom_id: str = Field(..., description="BOM ID to validate")
    validation_criteria: Optional[Dict[str, Any]] = Field(
        default_factory=dict, description="Custom validation criteria"
    )


class BOMCompareRequest(BaseModel):
    """Request for comparing BOMs"""

    bom_ids: List[str] = Field(..., min_length=2, description="BOM IDs to compare")
    comparison_type: str = Field(
        default="components",
        description="Type of comparison: components, cost, suppliers, lead_time",
    )


@router.post("/generate", response_model=Dict[str, Any])
async def generate_bom(
    request: BOMGenerateRequest,
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Generate a Bill of Materials for a product

    Uses the BOM Generator Agent with prompt chaining pattern
    """
    try:
        # Initialize BOM Generator Agent with required configuration
        agent_config = AgentConfig(
            name="BOM_Generator",
            persona="Expert aerospace BOM generator",
            description=(
                "Generates detailed Bills of Materials for aerospace "
                "turbine components"
            ),
            capabilities=[
                "bom_generation",
                "component_analysis",
                "standards_validation",
            ],
        )
        bom_agent = BOMGeneratorAgent(config=agent_config)

        # Generate BOM
        bom_result = await bom_agent.generate_bom(
            product_name=request.product_name,
            product_type=request.product_type,
            specifications=request.specifications,
            quantity=request.quantity,
            include_subassemblies=request.include_subassemblies,
            industry_standards=request.industry_standards,
            user_context=current_user,
        )

        # Generate BOM ID
        bom_id = f"BOM-{uuid4().hex[:8].upper()}"

        # Create BOM model
        bom = BOM(
            bom_id=bom_id,
            product_name=request.product_name,
            product_type=request.product_type,
            quantity=request.quantity,
            components=bom_result["components"],
            total_cost=bom_result["total_cost"],
            total_lead_time=bom_result["total_lead_time"],
            industry_standards=request.industry_standards,
            generated_by=current_user.get("user_id"),
            generated_at=datetime.now(timezone.utc),
            metadata={
                "specifications": request.specifications,
                "include_subassemblies": request.include_subassemblies,
                "validation_status": "pending",
            },
        )

        # In production, save to database
        # For now, store in memory
        bom_store[bom_id] = bom.model_dump()

        logger.info(f"BOM generated: {bom_id} for product: {request.product_name}")

        return {
            "bom_id": bom_id,
            "status": "generated",
            "product_name": request.product_name,
            "total_components": len(bom.components),
            "total_cost": bom.total_cost,
            "total_lead_time": bom.total_lead_time,
            "generated_at": bom.generated_at.isoformat(),
            "validation_required": True,
        }

    except Exception as e:
        logger.error(f"Failed to generate BOM: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate BOM: {str(e)}",
        )


@router.post("/{bom_id}/validate", response_model=Dict[str, Any])
async def validate_bom(
    bom_id: str,
    request: BOMValidateRequest,
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Validate a BOM against industry standards and business rules
    """
    if bom_id not in bom_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"BOM {bom_id} not found"
        )

    try:
        # Get BOM from store
        bom_data = bom_store[bom_id]
        bom = BOM(**bom_data)

        # Initialize BOM Generator Agent with required configuration
        agent_config = AgentConfig(
            name="BOM_Validator",
            persona="Expert aerospace BOM validator",
            description="Validates Bills of Materials against industry standards",
            capabilities=[
                "bom_validation",
                "standards_compliance",
                "quality_assurance",
            ],
        )
        bom_agent = BOMGeneratorAgent(config=agent_config)

        # Validate BOM
        validation_result = await bom_agent.validate_bom(
            bom=bom,
            validation_criteria=request.validation_criteria or {},
            user_context=current_user,
        )

        # Update BOM with validation results
        bom.validation_result = validation_result
        bom.metadata["validation_status"] = (
            "validated" if validation_result.is_valid else "failed"
        )
        bom.metadata["validated_at"] = datetime.now(timezone.utc).isoformat()
        bom.metadata["validated_by"] = current_user.get("user_id")

        # Update store
        bom_store[bom_id] = bom.model_dump()

        logger.info(f"BOM validated: {bom_id}, Valid: {validation_result.is_valid}")

        return {
            "bom_id": bom_id,
            "validation_status": "valid" if validation_result.is_valid else "invalid",
            "is_valid": validation_result.is_valid,
            "score": validation_result.score,
            "issues": validation_result.issues,
            "recommendations": validation_result.recommendations,
            "validated_at": bom.metadata["validated_at"],
        }

    except Exception as e:
        logger.error(f"Failed to validate BOM: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate BOM: {str(e)}",
        )


@router.post("/compare", response_model=Dict[str, Any])
async def compare_boms(
    request: BOMCompareRequest,
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Compare multiple BOMs for cost, components, suppliers, etc.
    """
    # Verify all BOMs exist
    for bom_id in request.bom_ids:
        if bom_id not in bom_store:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=f"BOM {bom_id} not found"
            )

    try:
        # Load BOMs
        boms = [BOM(**bom_store[bom_id]) for bom_id in request.bom_ids]

        # Initialize BOM Generator Agent with required configuration
        agent_config = AgentConfig(
            name="BOM_Comparator",
            persona="Expert aerospace BOM comparator",
            description="Compares Bills of Materials for cost and component analysis",
            capabilities=["bom_comparison", "cost_analysis", "component_matching"],
        )
        bom_agent = BOMGeneratorAgent(config=agent_config)

        # Compare BOMs
        comparison_result = await bom_agent.compare_boms(
            boms=boms,
            comparison_type=request.comparison_type,
            user_context=current_user,
        )

        logger.info(
            f"BOMs compared: {request.bom_ids}, Type: {request.comparison_type}"
        )

        return {
            "comparison_type": request.comparison_type,
            "bom_ids": request.bom_ids,
            "results": comparison_result,
            "summary": generate_comparison_summary(comparison_result),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    except Exception as e:
        logger.error(f"Failed to compare BOMs: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to compare BOMs: {str(e)}",
        )


@router.get("/{bom_id}", response_model=Dict[str, Any])
async def get_bom(
    bom_id: str,
    include_components: bool = Query(
        default=True, description="Include component details"
    ),
    include_validation: bool = Query(
        default=True, description="Include validation results"
    ),
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Get BOM details by ID
    """
    if bom_id not in bom_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"BOM {bom_id} not found"
        )

    bom_data = bom_store[bom_id]

    # Filter data based on query parameters
    response_data = {
        "bom_id": bom_data["bom_id"],
        "product_name": bom_data["product_name"],
        "product_type": bom_data["product_type"],
        "quantity": bom_data["quantity"],
        "total_cost": bom_data["total_cost"],
        "total_lead_time": bom_data["total_lead_time"],
        "generated_by": bom_data["generated_by"],
        "generated_at": bom_data["generated_at"],
        "industry_standards": bom_data["industry_standards"],
    }

    if include_components:
        response_data["components"] = bom_data["components"]
        response_data["component_count"] = len(bom_data["components"])

    if include_validation and "validation_result" in bom_data:
        response_data["validation_result"] = bom_data["validation_result"]
        response_data["validation_status"] = bom_data["metadata"].get(
            "validation_status", "pending"
        )

    response_data["metadata"] = bom_data["metadata"]

    return response_data


@router.get("", response_model=List[Dict[str, Any]])
async def list_boms(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    product_type: Optional[str] = Query(None),
    validation_status: Optional[str] = Query(None),
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    List BOMs with filtering options
    """
    filtered_boms = []

    for bom_id, bom_data in bom_store.items():
        # Apply filters
        if product_type and bom_data["product_type"] != product_type:
            continue

        if validation_status:
            bom_status = bom_data["metadata"].get("validation_status", "pending")
            if bom_status != validation_status:
                continue

        # Add to filtered list
        filtered_boms.append(
            {
                "bom_id": bom_id,
                "product_name": bom_data["product_name"],
                "product_type": bom_data["product_type"],
                "total_cost": bom_data["total_cost"],
                "total_lead_time": bom_data["total_lead_time"],
                "component_count": len(bom_data["components"]),
                "generated_by": bom_data["generated_by"],
                "generated_at": bom_data["generated_at"],
                "validation_status": bom_data["metadata"].get(
                    "validation_status", "pending"
                ),
            }
        )

    # Sort by generation date (newest first)
    filtered_boms.sort(key=lambda x: x["generated_at"], reverse=True)

    return filtered_boms[skip : skip + limit]


@router.delete("/{bom_id}")
async def delete_bom(
    bom_id: str, current_user: Dict = Depends(AuthenticationMiddleware.get_current_user)
):
    """
    Delete a BOM (soft delete)
    """
    if bom_id not in bom_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"BOM {bom_id} not found"
        )

    # Check authorization (only admin or creator can delete)
    bom_data = bom_store[bom_id]
    if bom_data["generated_by"] != current_user.get(
        "user_id"
    ) and "admin" not in current_user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this BOM",
        )

    # Soft delete (mark as deleted)
    bom_store[bom_id]["metadata"]["deleted"] = True
    bom_store[bom_id]["metadata"]["deleted_at"] = datetime.now(timezone.utc).isoformat()
    bom_store[bom_id]["metadata"]["deleted_by"] = current_user.get("user_id")

    logger.info(f"BOM marked as deleted: {bom_id}")

    return {
        "bom_id": bom_id,
        "status": "deleted",
        "message": "BOM marked as deleted",
        "deleted_at": datetime.now(timezone.utc).isoformat(),
    }


# Helper functions and storage
bom_store: Dict[str, Dict[str, Any]] = {}


def generate_comparison_summary(comparison_result: Dict[str, Any]) -> Dict[str, Any]:
    """Generate summary of BOM comparison"""
    # This would be more sophisticated in production
    return {
        "total_boms_compared": len(comparison_result.get("bom_details", [])),
        "cost_range": comparison_result.get("cost_range", {}),
        "lead_time_range": comparison_result.get("lead_time_range", {}),
        "common_components": comparison_result.get("common_components", 0),
        "unique_components": comparison_result.get("unique_components", 0),
    }
