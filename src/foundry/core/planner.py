from __future__ import annotations

import hashlib
import re

from foundry.core.registry import Registry
from foundry.core.types import ExecutionPlan, PlanStep


class Planner:
    def __init__(self, registry: Registry) -> None:
        self.skill_registry = registry.skills()

    def plan(
        self,
        task: str,
        target: str = ".",
        *,
        url: str | None = None,
        apply_fixes: bool = False,
    ) -> ExecutionPlan:
        if not task.strip():
            raise ValueError("Task must not be empty.")
        project_id = self._project_id(task, target)
        lower = task.lower()
        java = any(word in lower for word in ("java", "maven", "gradle", "compilation", "compile"))
        selected = self._select_skills(lower)
        steps: list[PlanStep]
        if java:
            selected = tuple(dict.fromkeys(("enterprise-discovery", "system-design", "security-review", "evaluation-design", *selected)))
            steps = self._java_steps(task, target, project_id, selected, apply_fixes)
        else:
            steps = self._general_steps(task, target, url, selected)
        return ExecutionPlan(project_id, task, selected, steps)

    def _select_skills(self, task: str) -> tuple[str, ...]:
        selected = [
            skill_id
            for skill_id, metadata in self.skill_registry.items()
            if any(str(trigger).lower() in task for trigger in metadata.get("triggers", ()))
        ]
        if not selected:
            selected = ["enterprise-discovery", "business-analysis", "system-design"]
        return tuple(dict.fromkeys(selected))[:4]

    def _general_steps(
        self, task: str, target: str, url: str | None, selected: tuple[str, ...]
    ) -> list[PlanStep]:
        arguments = {"path": target, "url": url} if url else {"path": target}
        steps = [
            PlanStep(
                "discover",
                "discovery-agent",
                "enterprise-discovery",
                "filesystem.list",
                "Inventory the task scope and available artifacts.",
                arguments={"path": target, "recursive": True},
            )
        ]
        for index, skill in enumerate(selected):
            if skill == "enterprise-discovery":
                continue
            agent = self._agent_for(skill)
            steps.append(
                PlanStep(
                    f"skill-{index + 1}",
                    agent,
                    skill,
                    "",
                    f"Execute {skill}.",
                    arguments,
                    dependencies=("discover",),
                )
            )
        steps.extend(
            [
                PlanStep(
                    "evaluate",
                    "review-agent",
                    "evaluation-design",
                    "",
                    "Verify output quality and enterprise readiness.",
                    arguments,
                    dependencies=tuple(step.id for step in steps[1:]) or ("discover",),
                    continue_on_dependency_failure=True,
                ),
                PlanStep(
                    "report",
                    "reporting-agent",
                    "",
                    "report.generate",
                    "Generate the final execution report.",
                    arguments={
                        "path": f".runtime/reports/{self._project_id(task, target)}.md",
                        "title": "Autonomous Foundry Execution Report",
                        "sections": "$execution.summary",
                        "overwrite": True,
                    },
                    dependencies=("evaluate",),
                    requires_approval=True,
                    continue_on_dependency_failure=True,
                ),
            ]
        )
        return steps

    def _java_steps(
        self,
        task: str,
        target: str,
        project_id: str,
        selected: tuple[str, ...],
        apply_fixes: bool,
    ) -> list[PlanStep]:
        steps = [
            PlanStep(
                "discover",
                "java-specialist",
                "enterprise-discovery",
                "java.analyze",
                "Inspect Java sources and build structure.",
                arguments={"path": target},
            ),
            PlanStep(
                "compile",
                "java-specialist",
                "",
                "java.maven",
                "Compile the Java project and capture diagnostics.",
                arguments={"cwd": target, "goal": "compile"},
                parallel_group="build-analysis",
            ),
            PlanStep(
                "dependencies",
                "java-specialist",
                "",
                "java.maven",
                "Inspect dependency resolution and versions.",
                arguments={"cwd": target, "goal": "dependency:tree"},
                parallel_group="build-analysis",
            ),
        ]
        if apply_fixes:
            steps.append(
                PlanStep(
                    "safe-fixes",
                    "java-specialist",
                    "",
                    "java.apply_safe_fixes",
                    "Apply approved conservative Java import fixes.",
                    arguments={"path": target, "build_output": "$compile.data"},
                    dependencies=("compile",),
                    requires_approval=True,
                    continue_on_dependency_failure=True,
                )
            )
        steps.append(
            PlanStep(
                "tests",
                "java-specialist",
                "",
                "java.maven",
                "Run the Java test suite after analysis or approved fixes.",
                arguments={"cwd": target, "goal": "test"},
                dependencies=("safe-fixes",) if apply_fixes else ("compile",),
                continue_on_dependency_failure=True,
            )
        )
        steps.extend(
            [
                PlanStep(
                    "security",
                    "review-agent",
                    "security-review",
                    "",
                    "Review source and configuration for security findings.",
                    arguments={"path": target},
                    dependencies=("discover", "tests"),
                    continue_on_dependency_failure=True,
                ),
                PlanStep(
                    "evaluate",
                    "review-agent",
                    "evaluation-design",
                    "",
                    "Evaluate correctness, reliability, security and governance evidence.",
                    arguments={"path": target},
                    dependencies=("security",),
                    continue_on_dependency_failure=True,
                ),
                PlanStep(
                    "report",
                    "reporting-agent",
                    "",
                    "report.generate",
                    "Generate a Java project analysis report.",
                    arguments={
                        "path": f".runtime/reports/{project_id}.md",
                        "title": "Java Project Autonomous Analysis",
                        "sections": "$execution.summary",
                        "overwrite": True,
                    },
                    dependencies=("evaluate",),
                    requires_approval=True,
                    continue_on_dependency_failure=True,
                ),
            ]
        )
        return steps

    @staticmethod
    def _agent_for(skill: str) -> str:
        if skill in {"enterprise-discovery", "business-analysis", "workflow-mining"}:
            return "discovery-agent"
        if skill in {"security-review", "evaluation-design", "knowledge-graph-design"}:
            return "review-agent"
        if skill == "industry-research":
            return "research-agent"
        return "architecture-agent"

    @staticmethod
    def _project_id(task: str, target: str) -> str:
        digest = hashlib.sha256(f"{task}\0{target}".encode("utf-8")).hexdigest()[:12]
        stem = re.sub(r"[^a-z0-9]+", "-", task.lower()).strip("-")[:24] or "task"
        return f"{stem}-{digest}"
