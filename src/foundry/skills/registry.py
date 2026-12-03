from __future__ import annotations

from typing import Any

from foundry.core.types import ValidationError
from foundry.skills.base import ExecutableSkill, SkillContext
from foundry.skills.implemented import (
    AgentDesign,
    ApiDesign,
    BusinessAnalysis,
    DatabaseDesign,
    DeploymentDesign,
    EnterpriseDiscovery,
    EvaluationDesign,
    IndustryResearch,
    IntegrationDesign,
    KnowledgeGraphDesign,
    MonitoringDesign,
    SecurityReview,
    SystemDesign,
    WorkflowMining,
)


class SkillRegistry:
    def __init__(self) -> None:
        classes = (
            EnterpriseDiscovery,
            BusinessAnalysis,
            WorkflowMining,
            KnowledgeGraphDesign,
            AgentDesign,
            SystemDesign,
            IntegrationDesign,
            ApiDesign,
            DatabaseDesign,
            SecurityReview,
            EvaluationDesign,
            DeploymentDesign,
            MonitoringDesign,
            IndustryResearch,
        )
        self.items = {skill.name: skill for skill in (cls() for cls in classes)}

    def list(self) -> list[dict[str, Any]]:
        return [
            {
                "name": skill.name,
                "purpose": skill.purpose,
                "required_inputs": list(skill.required_inputs),
                "dependencies": list(skill.dependencies),
            }
            for skill in self.items.values()
        ]

    def execute(self, name: str, context: SkillContext) -> dict[str, Any]:
        try:
            skill = self.items[name]
        except KeyError as exc:
            raise ValidationError(f"Unknown skill: {name}") from exc
        try:
            return {"skill": name, "status": "succeeded", "data": skill.execute(context)}
        except Exception as exc:
            recovered = skill.recover(exc, context)
            if recovered is not None:
                return {"skill": name, "status": "recovered", "data": recovered}
            return {
                "skill": name,
                "status": "failed",
                "error_type": type(exc).__name__,
                "message": str(exc),
            }
