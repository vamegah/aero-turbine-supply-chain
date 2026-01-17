"""
Monitoring endpoints for system observability and metrics
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

import GPUtil
import psutil
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ...services.monitoring_service import MonitoringService
from ..middleware.authentication import AuthenticationMiddleware

logger = logging.getLogger(__name__)
router = APIRouter()


# Pydantic Models
class SystemMetrics(BaseModel):
    """System metrics response"""

    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    memory_available_gb: float
    disk_usage_percent: float
    network_bytes_sent: int
    network_bytes_recv: int
    gpu_utilization: Optional[float] = None
    gpu_memory_percent: Optional[float] = None


class AgentMetrics(BaseModel):
    """Agent performance metrics"""

    agent_name: str
    total_requests: int
    successful_requests: int
    failed_requests: int
    average_response_time: float
    error_rate: float
    last_activity: datetime
    token_usage: Dict[str, int]


class WorkflowMetrics(BaseModel):
    """Workflow performance metrics"""

    total_workflows: int
    completed_workflows: int
    failed_workflows: int
    average_completion_time: float
    workflows_by_type: Dict[str, int]
    workflows_by_status: Dict[str, int]


class LLMMetrics(BaseModel):
    """LLM usage metrics"""

    total_tokens: int
    prompt_tokens: int
    completion_tokens: int
    total_cost: float
    requests_by_model: Dict[str, int]
    average_tokens_per_request: float


@router.get("/system", response_model=SystemMetrics)
async def get_system_metrics(
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Get current system metrics

    Requires admin role
    """
    if "admin" not in current_user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required"
        )

    try:
        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=1)

        # Memory metrics
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        memory_available_gb = memory.available / (1024**3)

        # Disk metrics
        disk = psutil.disk_usage("/")
        disk_usage_percent = disk.percent

        # Network metrics
        net_io = psutil.net_io_counters()
        network_bytes_sent = net_io.bytes_sent
        network_bytes_recv = net_io.bytes_recv

        # GPU metrics (if available)
        gpu_utilization = None
        gpu_memory_percent = None

        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0]  # Get first GPU
                gpu_utilization = gpu.load * 100
                gpu_memory_percent = gpu.memoryUtil * 100
        except Exception as e:
            logger.debug(f"GPU metrics unavailable: {e}")
            pass  # GPU not available

        return SystemMetrics(
            timestamp=datetime.now(timezone.utc),
            cpu_percent=cpu_percent,
            memory_percent=memory_percent,
            memory_available_gb=round(memory_available_gb, 2),
            disk_usage_percent=disk_usage_percent,
            network_bytes_sent=network_bytes_sent,
            network_bytes_recv=network_bytes_recv,
            gpu_utilization=gpu_utilization,
            gpu_memory_percent=gpu_memory_percent,
        )

    except Exception as e:
        logger.error(f"Failed to get system metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get system metrics: {str(e)}",
        )


@router.get("/agents", response_model=List[AgentMetrics])
async def get_agent_metrics(
    time_range: str = Query(default="1h", description="Time range: 1h, 24h, 7d, 30d"),
    agent_name: Optional[str] = Query(None, description="Filter by agent name"),
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Get agent performance metrics
    """
    if "admin" not in current_user.get(
        "roles", []
    ) and "manager" not in current_user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin or manager role required",
        )

    try:
        monitoring_service = MonitoringService()

        # Parse time range
        if time_range == "1h":
            start_time = datetime.now(timezone.utc) - timedelta(hours=1)
        elif time_range == "24h":
            start_time = datetime.now(timezone.utc) - timedelta(days=1)
        elif time_range == "7d":
            start_time = datetime.now(timezone.utc) - timedelta(days=7)
        elif time_range == "30d":
            start_time = datetime.now(timezone.utc) - timedelta(days=30)
        else:
            start_time = datetime.now(timezone.utc) - timedelta(hours=1)

        # Get agent metrics
        agent_metrics = await monitoring_service.get_agent_metrics(
            start_time=start_time, agent_name=agent_name
        )

        return agent_metrics

    except Exception as e:
        logger.error(f"Failed to get agent metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get agent metrics: {str(e)}",
        )


@router.get("/workflows", response_model=WorkflowMetrics)
async def get_workflow_metrics(
    time_range: str = Query(default="24h", description="Time range: 1h, 24h, 7d, 30d"),
    workflow_type: Optional[str] = Query(None, description="Filter by workflow type"),
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Get workflow performance metrics
    """
    try:
        monitoring_service = MonitoringService()

        # Parse time range
        if time_range == "1h":
            start_time = datetime.now(timezone.utc) - timedelta(hours=1)
        elif time_range == "24h":
            start_time = datetime.now(timezone.utc) - timedelta(days=1)
        elif time_range == "7d":
            start_time = datetime.now(timezone.utc) - timedelta(days=7)
        elif time_range == "30d":
            start_time = datetime.now(timezone.utc) - timedelta(days=30)
        else:
            start_time = datetime.now(timezone.utc) - timedelta(days=1)

        # Get workflow metrics
        metrics = await monitoring_service.get_workflow_metrics(
            start_time=start_time, workflow_type=workflow_type
        )

        return WorkflowMetrics(**metrics)

    except Exception as e:
        logger.error(f"Failed to get workflow metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get workflow metrics: {str(e)}",
        )


@router.get("/llm", response_model=LLMMetrics)
async def get_llm_metrics(
    time_range: str = Query(default="24h", description="Time range: 1h, 24h, 7d, 30d"),
    model_name: Optional[str] = Query(None, description="Filter by model name"),
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Get LLM usage and cost metrics

    Requires admin role
    """
    if "admin" not in current_user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required"
        )

    try:
        monitoring_service = MonitoringService()

        # Parse time range
        if time_range == "1h":
            start_time = datetime.now(timezone.utc) - timedelta(hours=1)
        elif time_range == "24h":
            start_time = datetime.now(timezone.utc) - timedelta(days=1)
        elif time_range == "7d":
            start_time = datetime.now(timezone.utc) - timedelta(days=7)
        elif time_range == "30d":
            start_time = datetime.now(timezone.utc) - timedelta(days=30)
        else:
            start_time = datetime.now(timezone.utc) - timedelta(days=1)

        # Get LLM metrics
        metrics = await monitoring_service.get_llm_metrics(
            start_time=start_time, model_name=model_name
        )

        return LLMMetrics(**metrics)

    except Exception as e:
        logger.error(f"Failed to get LLM metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get LLM metrics: {str(e)}",
        )


@router.get("/alerts")
async def get_alerts(
    severity: Optional[str] = Query(
        None, description="Filter by severity: info, warning, error, critical"
    ),
    resolved: Optional[bool] = Query(None, description="Filter by resolved status"),
    limit: int = Query(default=100, ge=1, le=1000),
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Get system alerts and notifications
    """
    if "admin" not in current_user.get(
        "roles", []
    ) and "manager" not in current_user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin or manager role required",
        )

    try:
        monitoring_service = MonitoringService()

        alerts = await monitoring_service.get_alerts(
            severity=severity, resolved=resolved, limit=limit
        )

        return {
            "total_alerts": len(alerts),
            "alerts": alerts,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    except Exception as e:
        logger.error(f"Failed to get alerts: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get alerts: {str(e)}",
        )


@router.get("/logs")
async def get_logs(
    level: Optional[str] = Query(
        None, description="Log level: DEBUG, INFO, WARNING, ERROR, CRITICAL"
    ),
    agent: Optional[str] = Query(None, description="Filter by agent name"),
    workflow_id: Optional[str] = Query(None, description="Filter by workflow ID"),
    limit: int = Query(default=100, ge=1, le=1000),
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Get system logs with filtering
    """
    if "admin" not in current_user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required"
        )

    try:
        monitoring_service = MonitoringService()

        logs = await monitoring_service.get_logs(
            level=level, agent=agent, workflow_id=workflow_id, limit=limit
        )

        return {
            "total_logs": len(logs),
            "logs": logs,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    except Exception as e:
        logger.error(f"Failed to get logs: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get logs: {str(e)}",
        )


@router.get("/stream")
async def stream_monitoring_events(
    event_types: List[str] = Query(
        default=["system", "workflow", "agent"],
        description="Event types to stream: system, workflow, agent, llm",
    ),
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Stream real-time monitoring events

    Requires admin role
    """
    if "admin" not in current_user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required"
        )

    async def event_generator():
        """Generate Server-Sent Events for monitoring"""
        monitoring_service = MonitoringService()

        # Initial state
        last_system_metrics = None
        last_agent_metrics = {}

        while True:
            try:
                current_time = datetime.now(timezone.utc)

                # System metrics (every 5 seconds)
                if "system" in event_types and current_time.second % 5 == 0:
                    system_metrics = await get_system_metrics(current_user)
                    if system_metrics != last_system_metrics:
                        metrics_data = {
                            "type": "system",
                            "timestamp": current_time.isoformat(),
                            "data": system_metrics.dict(),
                        }
                        yield f"data: {json.dumps(metrics_data)}\n\n"
                        last_system_metrics = system_metrics

                # Agent metrics (every 10 seconds)
                if "agent" in event_types and current_time.second % 10 == 0:
                    agent_metrics_list = await get_agent_metrics(
                        "1h", None, current_user
                    )
                    for agent_metrics in agent_metrics_list:
                        agent_name = agent_metrics.agent_name
                        if (
                            agent_name not in last_agent_metrics
                            or last_agent_metrics[agent_name] != agent_metrics
                        ):
                            agent_data = {
                                "type": "agent",
                                "timestamp": current_time.isoformat(),
                                "data": agent_metrics.dict(),
                            }
                            yield f"data: {json.dumps(agent_data)}\n\n"
                            last_agent_metrics[agent_name] = agent_metrics

                # Workflow events (real-time)
                if "workflow" in event_types:
                    workflow_events = (
                        await monitoring_service.get_recent_workflow_events(limit=10)
                    )
                    for event in workflow_events:
                        event_data = {
                            "type": "workflow_event",
                            "timestamp": current_time.isoformat(),
                            "data": event,
                        }
                        yield f"data: {json.dumps(event_data)}\n\n"

                # LLM events (real-time)
                if "llm" in event_types:
                    llm_events = await monitoring_service.get_recent_llm_events(
                        limit=10
                    )
                    for event in llm_events:
                        llm_data = {
                            "type": "llm_event",
                            "timestamp": current_time.isoformat(),
                            "data": event,
                        }
                        yield f"data: {json.dumps(llm_data)}\n\n"

                # Send heartbeat
                heartbeat_data = {
                    "type": "heartbeat",
                    "timestamp": current_time.isoformat(),
                }
                yield f"data: {json.dumps(heartbeat_data)}\n\n"

                await asyncio.sleep(1)

            except Exception as e:
                logger.error(f"Error in monitoring stream: {str(e)}")
                error_data = {
                    "type": "error",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "error": str(e),
                }
                yield f"data: {json.dumps(error_data)}\n\n"
                await asyncio.sleep(5)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/dashboard")
async def get_monitoring_dashboard(
    current_user: Dict = Depends(AuthenticationMiddleware.get_current_user),
):
    """
    Get comprehensive monitoring dashboard data

    Requires admin or manager role
    """
    if "admin" not in current_user.get(
        "roles", []
    ) and "manager" not in current_user.get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin or manager role required",
        )

    try:
        monitoring_service = MonitoringService()

        # Get all metrics in parallel
        system_task = asyncio.create_task(get_system_metrics(current_user))
        agents_task = asyncio.create_task(get_agent_metrics("1h", None, current_user))
        workflows_task = asyncio.create_task(
            get_workflow_metrics("24h", None, current_user)
        )
        llm_task = asyncio.create_task(get_llm_metrics("24h", None, current_user))
        alerts_task = asyncio.create_task(monitoring_service.get_alerts(limit=10))

        # Wait for all tasks
        system_metrics = await system_task
        agent_metrics = await agents_task
        workflow_metrics = await workflows_task
        llm_metrics = await llm_task
        alerts = await alerts_task

        # Calculate additional metrics
        total_agents = len(agent_metrics)
        active_agents = sum(
            1
            for agent in agent_metrics
            if (datetime.now(timezone.utc) - agent.last_activity).total_seconds() < 300
        )  # 5 minutes

        # Prepare dashboard data
        dashboard = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "system": system_metrics.dict(),
            "agents": {
                "total": total_agents,
                "active": active_agents,
                "top_performers": sorted(
                    agent_metrics, key=lambda x: x.successful_requests, reverse=True
                )[:5],
                "error_prone": [
                    agent.dict()
                    for agent in agent_metrics
                    if agent.error_rate > 0.1  # 10% error rate
                ][:5],
            },
            "workflows": {
                **workflow_metrics.dict(),
                "completion_rate": (
                    workflow_metrics.completed_workflows
                    / workflow_metrics.total_workflows
                    * 100
                    if workflow_metrics.total_workflows > 0
                    else 0
                ),
                "recent_failures": await monitoring_service.get_recent_failed_workflows(
                    limit=5
                ),
            },
            "llm": {
                **llm_metrics.dict(),
                "cost_per_hour": llm_metrics.total_cost / 24,  # Assuming 24h period
                "most_used_model": (
                    max(llm_metrics.requests_by_model.items(), key=lambda x: x[1])[0]
                    if llm_metrics.requests_by_model
                    else "None"
                ),
            },
            "alerts": {
                "total": len(alerts),
                "unresolved": sum(
                    1 for alert in alerts if not alert.get("resolved", False)
                ),
                "recent": alerts[:5],
            },
            "performance_trends": await monitoring_service.get_performance_trends(
                hours=24
            ),
        }

        return dashboard

    except Exception as e:
        logger.error(f"Failed to get dashboard data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dashboard data: {str(e)}",
        )
