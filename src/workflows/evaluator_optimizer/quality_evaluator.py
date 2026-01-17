"""
Quality evaluation agent implementing Evaluator-Optimizer pattern.
Evaluates workflow outputs and provides actionable feedback for improvement.
"""

import logging
from typing import Any, Dict, List
import textwrap

# Semantic Kernel agents not available in version 0.9.4b1
from semantic_kernel.agents import ChatCompletionAgent

logger = logging.getLogger(__name__)


class QualityEvaluator:
    """
    Implements the Evaluator part of the Evaluator-Optimizer pattern.
    Critiques outputs and provides actionable feedback for refinement.
    """

    def __init__(self, kernel):
        self.kernel = kernel

        self.evaluation_agent = ChatCompletionAgent(
            kernel=kernel,
            name="QualityEvaluator",
            instructions=textwrap.dedent(
                """
                You are a quality evaluation expert for aerospace supply chain outputs.

                Evaluation Criteria:
                1. COMPLETENESS: All required information is present
                2. ACCURACY: Information is factually correct and precise
                3. CONSISTENCY: Output follows standard formats and templates
                4. COMPLIANCE: Meets aerospace industry standards and regulations
                5. ACTIONABILITY: Recommendations are specific and implementable

                For each criterion, provide:
                - Score (1-10)
                - Specific feedback on what's good
                - Specific, actionable suggestions for improvement

                Format your evaluation clearly with sections for each criterion.
                """
            ),
        )

        self.validation_agent = ChatCompletionAgent(
            kernel=kernel,
            name="ValidationSpecialist",
            instructions=textwrap.dedent(
                """
                Validate specific aspects of supply chain outputs:
                - Part numbers and specifications match industry standards
                - Quantities and units are correctly specified
                - Lead times are realistic and documented
                - Cost calculations are accurate
                - Compliance requirements are addressed

                Flag any discrepancies or missing validations.
                """
            ),
        )

        logger.info(
            "QualityEvaluator initialized with evaluation and validation agents"
        )

    async def evaluate(self, workflow_output: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate workflow output quality using the Evaluator-Optimizer pattern.
        Provides critique and actionable feedback for improvement.
        """
        try:
            # Prepare evaluation context
            evaluation_context = self._prepare_evaluation_context(workflow_output)

            # Get comprehensive evaluation
            evaluation_prompt = textwrap.dedent(
                f"""
                Evaluate the following supply chain workflow output:

                {evaluation_context}

                Provide a comprehensive quality evaluation using the criteria specified.
                Be specific, constructive, and actionable in your feedback.
                """
            )

            evaluation_result = await self.evaluation_agent.invoke(evaluation_prompt)

            # Get specific validations
            validation_prompt = textwrap.dedent(
                f"""
                Validate the technical aspects of this workflow output:

                {evaluation_context}

                Focus on technical accuracy, specifications, and compliance details.
                """
            )

            validation_result = await self.validation_agent.invoke(validation_prompt)

            # Parse and structure the evaluation
            structured_evaluation = self._parse_evaluation(
                evaluation_result.content, validation_result.content
            )

            logger.info("Quality evaluation completed successfully")

            return {
                "status": "success",
                "evaluation": structured_evaluation,
                "requires_optimization": structured_evaluation["overall_score"] < 8.0,
                "raw_evaluation": evaluation_result.content,
                "raw_validation": validation_result.content,
            }

        except Exception as e:
            logger.error(f"Quality evaluation failed: {str(e)}")
            return {
                "status": "error",
                "error": str(e),
                "evaluation": {},
                "requires_optimization": True,
            }

    def _prepare_evaluation_context(self, output: Dict[str, Any]) -> str:
        """Prepare workflow output for evaluation."""
        context_parts = []

        # Extract key information from output
        if "bom" in output:
            context_parts.append("BILL OF MATERIALS:")
            context_parts.append(str(output["bom"]))

        if "inventory" in output:
            context_parts.append("\nINVENTORY ANALYSIS:")
            context_parts.append(str(output["inventory"]))

        if "suppliers" in output:
            context_parts.append("\nSUPPLIER ANALYSIS:")
            context_parts.append(str(output["suppliers"]))

        if "purchase_orders" in output:
            context_parts.append("\nPURCHASE ORDERS:")
            context_parts.append(str(output["purchase_orders"]))

        # Add metadata if available
        if "metadata" in output:
            context_parts.append("\nWORKFLOW METADATA:")
            context_parts.append(str(output["metadata"]))

        return "\n".join(context_parts)

    def _parse_evaluation(
        self, evaluation_text: str, validation_text: str
    ) -> Dict[str, Any]:
        """Parse evaluation text into structured format."""
        # In production, this would use more sophisticated NLP parsing
        # For now, create a structured representation

        # Extract scores (simplified)
        import re

        scores = {}
        criteria = [
            "COMPLETENESS",
            "ACCURACY",
            "CONSISTENCY",
            "COMPLIANCE",
            "ACTIONABILITY",
        ]

        for criterion in criteria:
            pattern = f"{criterion}.*?(\\d(?:\\.\\d+)?)/10"
            match = re.search(pattern, evaluation_text, re.IGNORECASE)
            scores[criterion.lower()] = float(match.group(1)) if match else 5.0

        # Calculate overall score
        overall_score = sum(scores.values()) / len(scores)

        # Extract feedback snippets
        feedback_sections = []
        lines = evaluation_text.split("\n")
        current_section = None

        for line in lines:
            line = line.strip()
            if any(criterion.lower() in line.lower() for criterion in criteria):
                if current_section:
                    feedback_sections.append(current_section)
                current_section = {"criterion": line, "feedback": []}
            elif current_section and line:
                current_section["feedback"].append(line)

        if current_section:
            feedback_sections.append(current_section)

        # Extract validation issues, but treat explicit "no issues" as empty
        validation_issues = []
        vtext = validation_text.lower() if validation_text else ""
        if ("issue" in vtext or "problem" in vtext) and (
            "no issue" not in vtext and "no issues" not in vtext
        ):
            # Simplified issue extraction
            issue_lines = [
                line.strip() for line in validation_text.split("\n") if line.strip()
            ]
            # Filter out lines that explicitly state no issues
            issue_lines = [
                l
                for l in issue_lines
                if "no issue" not in l.lower() and "no issues" not in l.lower()
            ]
            validation_issues = issue_lines[:5]  # Get first 5 potential issues

        return {
            "overall_score": round(overall_score, 2),
            "criterion_scores": scores,
            "feedback_sections": feedback_sections,
            "validation_issues": validation_issues,
            "summary": self._generate_summary(overall_score, scores, validation_issues),
        }

    def _generate_summary(
        self, overall_score: float, scores: Dict[str, float], issues: List[str]
    ) -> str:
        """Generate an evaluation summary."""
        if overall_score >= 9.0:
            base_summary = "Excellent quality output. Minimal improvements needed."
        elif overall_score >= 7.0:
            base_summary = "Good quality output. Some areas for improvement."
        elif overall_score >= 5.0:
            base_summary = (
                "Average quality output. Significant improvements recommended."
            )
        else:
            base_summary = "Poor quality output. Major revisions required."

        # Identify weakest criteria
        weakest = min(scores.items(), key=lambda x: x[1])

        summary = f"{base_summary} Overall score: {overall_score}/10. "
        summary += f"Weakest area: {weakest[0]} ({weakest[1]}/10). "

        if issues:
            summary += f"Found {len(issues)} validation issues that need attention."

        return summary

    async def evaluate_batch(
        self, outputs: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Evaluate multiple workflow outputs."""
        evaluations = []

        for output in outputs:
            evaluation = await self.evaluate(output)
            evaluations.append(evaluation)

        # Generate comparative analysis
        if len(evaluations) > 1:
            comparative = self._generate_comparative_analysis(evaluations)
            for eval in evaluations:
                eval["comparative_analysis"] = comparative

        return evaluations

    def _generate_comparative_analysis(
        self, evaluations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate comparative analysis of multiple evaluations."""
        if len(evaluations) < 2:
            return {"message": "Insufficient data for comparative analysis"}

        # Calculate statistics
        overall_scores = [
            e["evaluation"]["overall_score"]
            for e in evaluations
            if e["status"] == "success"
        ]

        if not overall_scores:
            return {"message": "No successful evaluations to compare"}

        avg_score = sum(overall_scores) / len(overall_scores)
        best_score = max(overall_scores)
        worst_score = min(overall_scores)

        # Identify common issues
        all_issues = []
        for eval in evaluations:
            if "evaluation" in eval and "validation_issues" in eval["evaluation"]:
                all_issues.extend(eval["evaluation"]["validation_issues"])

        # Count issue frequency
        from collections import Counter

        common_issues = Counter(all_issues).most_common(3)

        recommendation = (
            f"Focus on improving {common_issues[0][0]}"
            if common_issues
            else "Focus on improving overall quality"
        )

        return {
            "number_of_outputs": len(evaluations),
            "average_score": round(avg_score, 2),
            "score_range": f"{worst_score:.2f} - {best_score:.2f}",
            "common_issues": common_issues,
            "recommendation": recommendation,
        }
