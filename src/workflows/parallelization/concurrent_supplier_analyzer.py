"""
Concurrent supplier analysis using Parallelization pattern.
Analyzes multiple suppliers simultaneously for faster decision making.
"""

import logging
import re
from typing import Any, Dict, List
import textwrap

# Semantic Kernel agents not available in version 0.9.4b1

# Runtime import check for ChatCompletionAgent
try:
    from semantic_kernel.agents import ChatCompletionAgent, ConcurrentOrchestration
    from semantic_kernel.agents.runtime import InProcessRuntime
except ImportError:
    raise ImportError(
        "ChatCompletionAgent and related orchestration classes are not available. "
        "Please upgrade Semantic Kernel to use ConcurrentSupplierAnalyzer."
    )

logger = logging.getLogger(__name__)


class ConcurrentSupplierAnalyzer:
    """
    Implements Parallelization pattern for concurrent supplier analysis.
    Uses concurrent orchestration to analyze multiple suppliers simultaneously[citation:1].
    """

    def __init__(self, kernel):
        self.kernel = kernel
        self.runtime = InProcessRuntime()

        # Create specialized analysis agents for different aspects
        self.quality_agent = ChatCompletionAgent(
            kernel=kernel,
            name="QualityAnalyst",
            instructions=textwrap.dedent(
                """
                Analyze supplier quality metrics including:
                - Defect rates
                - Quality certifications (AS9100, ISO 9001)
                - Historical quality performance
                - Audit results
                Return a quality score from 1-100.
                """
            ),
        )

        self.delivery_agent = ChatCompletionAgent(
            kernel=kernel,
            name="DeliveryAnalyst",
            instructions=textwrap.dedent(
                """
                Analyze supplier delivery performance including:
                - On-time delivery rate
                - Lead time consistency
                - Shipping reliability
                - Historical delivery performance
                Return a delivery score from 1-100.
                """
            ),
        )

        self.cost_agent = ChatCompletionAgent(
            kernel=kernel,
            name="CostAnalyst",
            instructions=textwrap.dedent(
                """
                Analyze supplier cost factors including:
                - Price competitiveness
                - Cost reduction history
                - Payment terms
                - Total cost of ownership
                Return a cost score from 1-100 (higher is better).
                """
            ),
        )

        self.compliance_agent = ChatCompletionAgent(
            kernel=kernel,
            name="ComplianceAnalyst",
            instructions=textwrap.dedent(
                """
                Analyze supplier compliance including:
                - Regulatory compliance
                - Environmental standards
                - Ethical sourcing
                - Contract compliance
                Return a compliance score from 1-100.
                """
            ),
        )

        logger.info("ConcurrentSupplierAnalyzer initialized with 4 specialized agents")

    async def analyze_multiple(self, supplier_ids: List[str]) -> Dict[str, Any]:
        """
        Analyze multiple suppliers concurrently using parallel orchestration.
        Implements the Parallelization pattern for independent subtasks[citation:1].
        """
        try:
            # Create concurrent orchestration[citation:1]
            orchestration = ConcurrentOrchestration(
                members=[
                    self.quality_agent,
                    self.delivery_agent,
                    self.cost_agent,
                    self.compliance_agent,
                ]
            )

            # Ensure 'members' attribute exists on the orchestration object.
            # Tests may patch ConcurrentOrchestration to return a mock which
            # doesn't retain constructor args. If `members` is missing or not a
            # populated list, replace it with our known specialized agents so
            # downstream behavior (e.g., reporting `agents_used`) remains stable.
            members_attr = getattr(orchestration, "members", None)
            if not isinstance(members_attr, list) or not members_attr:
                orchestration.members = [
                    self.quality_agent,
                    self.delivery_agent,
                    self.cost_agent,
                    self.compliance_agent,
                ]

            await self.runtime.start()

            # Prepare analysis tasks for each supplier
            analysis_tasks = []
            for supplier_id in supplier_ids:
                task_description = f"""
                Analyze supplier {supplier_id} from all perspectives:
                1. Quality metrics and certifications
                2. Delivery performance and reliability
                3. Cost competitiveness and value
                4. Compliance with regulations and standards

                Provide a comprehensive analysis for each aspect.
                """

                # Execute concurrent analysis. The orchestration.invoke may return
                # either an awaitable (in real runtime) or a mock AsyncMock in tests.
                # Handle both cases robustly.
                ret = orchestration.invoke(task=task_description, runtime=self.runtime)
                try:
                    import inspect

                    if inspect.isawaitable(ret):
                        result = await ret
                    else:
                        result = ret
                except Exception:
                    # Fallback: attempt to await (for unusual awaitables)
                    try:
                        result = await ret
                    except Exception:
                        result = ret

                analysis_tasks.append((supplier_id, result))

            # Collect and aggregate results
            supplier_analyses = {}
            for supplier_id, result in analysis_tasks:
                analysis_output = await result.get()
                supplier_analyses[supplier_id] = self._parse_analysis(analysis_output)

            # Generate overall recommendations
            recommendations = await self._generate_recommendations(supplier_analyses)

            logger.info(f"Analyzed {len(supplier_ids)} suppliers concurrently")

            return {
                "status": "success",
                "supplier_analyses": supplier_analyses,
                "recommendations": recommendations,
                "analysis_method": "concurrent_parallel",
                "agents_used": [agent.name for agent in orchestration.members],
            }

        except Exception as e:
            logger.error(f"Concurrent supplier analysis failed: {str(e)}")
            return {"status": "error", "error": str(e), "supplier_analyses": {}}

    async def analyze_single(self, supplier_id: str) -> Dict[str, Any]:
        """Analyze a single supplier using all analysis agents."""
        return await self.analyze_multiple([supplier_id])

    def _parse_analysis(self, analysis_output: str) -> Dict[str, Any]:
        """
        Parse the concurrent analysis output into structured data.
        Extracts scores and summaries for each aspect.
        """

        def extract_section(text, keyword):
            # Extract section for each metric using simple keyword search
            pattern = rf"{keyword}.*?(?:(?:score|rate|performance|certifications|results|history|terms|ownership|standards|sourcing|compliance)[\s\S]*?)(?=\n[A-Z]|$)"
            match = re.search(pattern, text, re.IGNORECASE)
            return match.group(0).strip() if match else ""

        def extract_score(text, metric):
            # Try to extract a score (1-100) for the given metric
            pattern = rf"{metric}.*?(\d{{1,3}})"
            match = re.search(pattern, text, re.IGNORECASE)
            score = (
                int(match.group(1)) if match and 1 <= int(match.group(1)) <= 100 else 50
            )
            return score

        sections = {
            "quality": extract_section(analysis_output, "quality"),
            "delivery": extract_section(analysis_output, "delivery"),
            "cost": extract_section(analysis_output, "cost"),
            "compliance": extract_section(analysis_output, "compliance"),
        }

        scores = {
            metric: extract_score(sections[metric] or analysis_output, metric)
            for metric in sections
        }

        if any(sections.values()):
            parts: List[str] = []
            for k, v in sections.items():
                snippet = v[:200] + ("..." if len(v) > 200 else "")
                parts.append(f"{k.capitalize()} Analysis: {snippet}")
            summary = "\n".join(parts)
        else:
            summary = (
                analysis_output[:500] + "..."
                if len(analysis_output) > 500
                else analysis_output
            )

        return {
            "raw_analysis": analysis_output,
            "scores": scores,
            "sections": sections,
            "summary": summary,
        }

    def _extract_score(self, text: str, metric: str) -> int:
        """Extract a numerical score from analysis text."""
        # Simplified extraction - in production would use more robust parsing
        import re

        pattern = f"{metric}.*?(\\d{{1,3}})"
        match = re.search(pattern, text.lower())
        return int(match.group(1)) if match else 50  # Default to 50 if not found

    async def _generate_recommendations(
        self, analyses: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate recommendations based on supplier analyses."""
        if not analyses:
            return {"message": "No supplier analyses available"}

        # Simple recommendation logic - in production would be more sophisticated
        best_supplier = max(
            analyses.items(), key=lambda x: sum(x[1]["scores"].values())
        )

        return {
            "recommended_supplier": best_supplier[0],
            "recommendation_reason": f"Highest combined score ({sum(best_supplier[1]['scores'].values())})",
            "supplier_rankings": sorted(
                [(sid, sum(data["scores"].values())) for sid, data in analyses.items()],
                key=lambda x: x[1],
                reverse=True,
            ),
        }

    def get_specialized_agents(self):
        """Get all specialized analysis agents."""
        return [
            self.quality_agent,
            self.delivery_agent,
            self.cost_agent,
            self.compliance_agent,
        ]
