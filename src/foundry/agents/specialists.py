from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from foundry.core.types import ExecutionStatus, PlanStep, ToolResult
from foundry.skills.base import SkillContext
from foundry.skills.registry import SkillRegistry
from foundry.tools.registry import ToolRegistry


@dataclass
class Agent:
    id: str
    purpose: str
    skills: tuple[str, ...]
    tools: tuple[str, ...] = ()
    memory: Any = None

    def execute(self, step: PlanStep, context: SkillContext) -> ToolResult:
        if step.skill and step.skill not in self.skills and self.skills:
            return ToolResult(
                step.tool or step.skill,
                ExecutionStatus.FAILED,
                error_type="AgentCapabilityError",
                message=f"Agent {self.id} does not own skill {step.skill}",
            )
        if step.tool and self.tools and step.tool not in self.tools:
            return ToolResult(
                step.tool,
                ExecutionStatus.FAILED,
                error_type="AgentCapabilityError",
                message=f"Agent {self.id} is not permitted to use tool {step.tool}",
            )
        if step.tool:
            tool_result = context.tools.execute(step.tool, step.arguments)
            if not step.skill:
                return tool_result
        else:
            tool_result = None

        skill_result = None
        if step.skill:
            skill_context = SkillContext(
                context.workspace,
                context.task,
                context.project_id,
                context.tools,
                step.arguments,
                context.step_results,
                context.memory,
                context.skill_registry,
                context.recalled_context,
            )
            skill_result = (
                context.skill_registry.execute(step.skill, skill_context)
                if context.skill_registry
                else None
            )
        if skill_result is None and step.skill:
            return ToolResult(
                step.skill,
                ExecutionStatus.FAILED,
                error_type="RegistryError",
                message="No skill registry was provided.",
            )
        if skill_result and skill_result["status"] == "failed":
            return ToolResult(
                step.skill,
                ExecutionStatus.FAILED,
                message=skill_result.get("message", "Skill failed."),
                error_type=skill_result.get("error_type"),
            )
        if tool_result and tool_result.status != ExecutionStatus.SUCCEEDED:
            return tool_result
        return ToolResult(
            step.tool or step.skill,
            ExecutionStatus.SUCCEEDED,
            data={
                **({"tool": tool_result.data} if tool_result else {}),
                **({"skill": skill_result} if skill_result else {}),
            },
            message="Agent step completed.",
        )


class AgentRegistry:
    def __init__(self, all_skill_names: tuple[str, ...]) -> None:
        self.items = {
            "discovery-agent": Agent(
                "discovery-agent",
                "Discover enterprise and technical evidence.",
                ("enterprise-discovery", "business-analysis", "workflow-mining"),
                ("filesystem.list", "filesystem.read", "filesystem.search", "java.analyze"),
            ),
            "java-specialist": Agent(
                "java-specialist",
                "Analyze and validate Java projects.",
                ("enterprise-discovery", "system-design", "evaluation-design", "security-review"),
                ("java.analyze", "java.maven", "java.gradle", "java.apply_safe_fixes"),
            ),
            "architecture-agent": Agent(
                "architecture-agent",
                "Design systems, agents, APIs, data and integrations.",
                tuple(
                    name
                    for name in all_skill_names
                    if name
                    in {
                        "agent-design",
                        "system-design",
                        "integration-design",
                        "api-design",
                        "database-design",
                        "deployment-design",
                        "monitoring-design",
                    }
                ),
            ),
            "review-agent": Agent(
                "review-agent",
                "Evaluate security and enterprise readiness.",
                ("security-review", "evaluation-design", "knowledge-graph-design"),
                ("filesystem.search", "java.analyze"),
            ),
            "research-agent": Agent(
                "research-agent",
                "Perform bounded approved industry research.",
                ("industry-research",),
                ("api.request",),
            ),
            "reporting-agent": Agent(
                "reporting-agent",
                "Generate execution reports and project records.",
                all_skill_names,
                ("report.generate", "data.process"),
            ),
        }

    def get(self, name: str) -> Agent:
        if name not in self.items:
            return self.items["reporting-agent"]
        return self.items[name]
