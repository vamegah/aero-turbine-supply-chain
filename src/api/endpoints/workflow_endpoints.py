"""
Workflow endpoints for managing supply chain agentic workflows
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from ...services.semantic_kernel_service import SemanticKernelService
from ...workflows.supply_chain_orchestrator import SupplyChainOrchestrator
from ..middleware.authentication import AuthenticationMiddleware

logger = logging.getLogger(__name__)
router = APIRouter()


# Pydantic Models for request/response
class WorkflowRequest(BaseModel):
    """Request model for initiating workflow"""

    product_name: str = Field(..., description="Name of the product to process")
    product_spec: Dict[str, Any] = Field(..., description="Product specifications")
    workflow_type: str = Field(
        default="full",
        description=(
            "Type of workflow: full, bom_only, inventory_check, " "supplier_analysis"
        ),
    )
    priority: str = Field(
        default="normal", description="Priority: low, normal, high, critical"
    )
    callback_url: Optional[str] = Field(None, description="URL for webhook callback")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class WorkflowStatus(BaseModel):
    """Workflow status response"""

    workflow_id: str
    status: str  # pending, running, completed, failed, cancelled
    current_step: Optional[str]
    progress: float = Field(ge=0, le=100)
    start_time: datetime
    end_time: Optional[datetime]
    result: Optional[Dict[str, Any]]
    error: Optional[str]


class WorkflowStep(BaseModel):
    """Individual workflow step"""

    step_id: str
    agent: str
    status: str
    input: Optional[Dict[str, Any]]
    output: Optional[Dict[str, Any]]
    start_time: datetime
    end_time: Optional[datetime]
    duration: Optional[float]


# In-memory workflow storage (in production, use database)
workflow_store: Dict[str, Dict[str, Any]] = {}


@router.post("/initiate", response_model=Dict[str, Any])
async def initiate_workflow(
    request: WorkflowRequest,
    background_tasks: BackgroundTasks,
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Initiate a new supply chain workflow

    This endpoint starts a multi-agent workflow for generating BOMs,
    checking inventory, analyzing suppliers, and creating purchase orders.
    """
    try:
        # Generate workflow ID
        workflow_id = str(uuid4())

        # Initialize workflow in store
        workflow_store[workflow_id] = {
            "workflow_id": workflow_id,
            "status": "pending",
            "request": request.model_dump(),
            "user_id": current_user.get("user_id"),
            "start_time": datetime.now(timezone.utc),
            "steps": [],
            "result": None,
            "error": None,
        }

        # Log workflow initiation
        logger.info(
            f"Workflow initiated: {workflow_id} for product: {request.product_name}"
        )

        # Start workflow in background
        background_tasks.add_task(execute_workflow, workflow_id, request, current_user)

        return {
            "workflow_id": workflow_id,
            "status": "initiated",
            "message": f"Workflow initiated for {request.product_name}",
            "monitor_url": f"/api/v1/workflows/{workflow_id}/status",
            "callback_url": request.callback_url,
        }

    except Exception as e:
        logger.error(f"Failed to initiate workflow: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initiate workflow: {str(e)}",
        )


@router.get("/{workflow_id}/status", response_model=WorkflowStatus)
async def get_workflow_status(
    workflow_id: str,
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Get status of a workflow
    """
    if workflow_id not in workflow_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow {workflow_id} not found",
        )

    workflow = workflow_store[workflow_id]

    # Check authorization
    if workflow["user_id"] != current_user.get(
        "user_id"
    ) and "admin" not in current_user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this workflow",
        )

    # Calculate progress
    progress = calculate_workflow_progress(workflow)

    return WorkflowStatus(
        workflow_id=workflow_id,
        status=workflow["status"],
        current_step=get_current_step(workflow),
        progress=progress,
        start_time=workflow["start_time"],
        end_time=workflow.get("end_time"),
        result=workflow.get("result"),
        error=workflow.get("error"),
    )


@router.get("/{workflow_id}/steps", response_model=List[WorkflowStep])
async def get_workflow_steps(
    workflow_id: str,
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Get all steps of a workflow
    """
    if workflow_id not in workflow_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow {workflow_id} not found",
        )

    workflow = workflow_store[workflow_id]

    # Check authorization
    if workflow["user_id"] != current_user.get(
        "user_id"
    ) and "admin" not in current_user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this workflow",
        )

    return workflow["steps"]


@router.post("/{workflow_id}/cancel")
async def cancel_workflow(
    workflow_id: str,
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Cancel a running workflow
    """
    if workflow_id not in workflow_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow {workflow_id} not found",
        )

    workflow = workflow_store[workflow_id]

    # Check authorization
    if workflow["user_id"] != current_user.get(
        "user_id"
    ) and "admin" not in current_user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to cancel this workflow",
        )

    if workflow["status"] not in ["pending", "running"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel workflow in {workflow['status']} status",
        )

    # Update workflow status
    workflow["status"] = "cancelled"
    workflow["end_time"] = datetime.now(timezone.utc)

    logger.info(f"Workflow cancelled: {workflow_id}")

    return {
        "workflow_id": workflow_id,
        "status": "cancelled",
        "message": "Workflow cancelled successfully",
    }


@router.get("/{workflow_id}/stream")
async def stream_workflow_updates(
    workflow_id: str,
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Stream real-time updates from a workflow
    """
    if workflow_id not in workflow_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow {workflow_id} not found",
        )

    workflow = workflow_store[workflow_id]

    # Check authorization
    if workflow["user_id"] != current_user.get(
        "user_id"
    ) and "admin" not in current_user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this workflow",
        )

    async def event_generator():
        """Generate Server-Sent Events for workflow updates"""
        last_step_count = len(workflow["steps"])

        while workflow["status"] in ["pending", "running"]:
            # Check for new steps
            current_steps = len(workflow["steps"])
            if current_steps > last_step_count:
                new_steps = workflow["steps"][last_step_count:]
                for step in new_steps:
                    payload = json.dumps({"type": "step_update", "data": step})
                    yield f"data: {payload}\n\n"
                last_step_count = current_steps

            # Send heartbeat
            heartbeat_payload = json.dumps(
                {
                    "type": "heartbeat",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )
            yield f"data: {heartbeat_payload}\n\n"

            await asyncio.sleep(1)

        # Send final update
        final_payload = json.dumps(
            {
                "type": "complete",
                "status": workflow["status"],
                "result": workflow.get("result"),
            }
        )
        yield f"data: {final_payload}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("", response_model=List[Dict[str, Any]])
async def list_workflows(
    skip: int = 0,
    limit: int = 50,
    status: Optional[str] = None,
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    List workflows for the current user
    """
    user_workflows = []

    for workflow_id, workflow in workflow_store.items():
        # Filter by user or admin
        if workflow["user_id"] == current_user.get(
            "user_id"
        ) or "admin" in current_user.get("roles", []):
            if status is None or workflow["status"] == status:
                user_workflows.append(
                    {
                        "workflow_id": workflow_id,
                        "product_name": workflow["request"]["product_name"],
                        "status": workflow["status"],
                        "start_time": workflow["start_time"],
                        "end_time": workflow.get("end_time"),
                        "user_id": workflow["user_id"],
                    }
                )

    # Sort by start time (newest first)
    user_workflows.sort(key=lambda x: x["start_time"], reverse=True)

    return user_workflows[skip : skip + limit]


# Helper functions
async def execute_workflow(workflow_id: str, request: WorkflowRequest, user: Dict):
    """Execute workflow in background"""
    try:
        # Update workflow status
        workflow_store[workflow_id]["status"] = "running"

        # Initialize Semantic Kernel service and get kernel
        sk_service = SemanticKernelService()
        kernel = await sk_service.get_or_create_kernel(kernel_name="workflow")

        # Initialize orchestrator with kernel
        orchestrator = SupplyChainOrchestrator(kernel)

        # Execute workflow based on type
        if request.workflow_type == "full":
            result = await orchestrator.execute_full_workflow(
                product_name=request.product_name,
                product_spec=request.product_spec,
                priority=request.priority,
                user_context=user,
            )
        elif request.workflow_type == "bom_only":
            result = await orchestrator.generate_bom_only(
                product_name=request.product_name, product_spec=request.product_spec
            )
        elif request.workflow_type == "inventory_check":
            result = await orchestrator.check_inventory_only(
                product_name=request.product_name, product_spec=request.product_spec
            )
        elif request.workflow_type == "supplier_analysis":
            result = await orchestrator.analyze_suppliers_only(
                product_name=request.product_name, product_spec=request.product_spec
            )
        else:
            raise ValueError(f"Unknown workflow type: {request.workflow_type}")

        # Update workflow store
        workflow_store[workflow_id].update(
            {
                "status": "completed",
                "end_time": datetime.now(timezone.utc),
                "result": result,
            }
        )

        # Send callback if provided
        if request.callback_url:
            await send_callback(request.callback_url, workflow_id, "completed", result)

        logger.info(f"Workflow completed: {workflow_id}")

    except Exception as e:
        # Update workflow store with error
        workflow_store[workflow_id].update(
            {
                "status": "failed",
                "end_time": datetime.now(timezone.utc),
                "error": str(e),
            }
        )

        # Send error callback if provided
        if request.callback_url:
            await send_callback(
                request.callback_url, workflow_id, "failed", {"error": str(e)}
            )

        logger.error(f"Workflow failed: {workflow_id}, Error: {str(e)}")


def calculate_workflow_progress(workflow: Dict[str, Any]) -> float:
    """Calculate workflow progress percentage"""
    if workflow["status"] == "completed":
        return 100.0
    elif workflow["status"] == "failed" or workflow["status"] == "cancelled":
        return 0.0

    # Estimate based on steps completed
    steps = workflow.get("steps", [])
    if not steps:
        return 0.0

    completed_steps = sum(1 for step in steps if step.get("status") == "completed")
    total_steps = len(steps)

    return (completed_steps / total_steps * 100) if total_steps > 0 else 0.0


def get_current_step(workflow: Dict[str, Any]) -> Optional[str]:
    """Get current step of workflow"""
    steps = workflow.get("steps", [])
    for step in reversed(steps):
        if step.get("status") in ["running", "pending"]:
            return step.get("step_id")
    return None


async def send_callback(url: str, workflow_id: str, status: str, data: Dict[str, Any]):
    """Send callback to external URL"""
    try:
        async with httpx.AsyncClient() as client:
            await client.post(
                url,
                json={
                    "workflow_id": workflow_id,
                    "status": status,
                    "data": data,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
                timeout=10.0,
            )
    except Exception as e:
        logger.error(f"Failed to send callback: {str(e)}")
