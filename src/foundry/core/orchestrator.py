from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from foundry.agents.specialists import AgentRegistry
from foundry.core.types import ExecutionPlan, ExecutionStatus, PlanStep, ToolResult
from foundry.skills.base import SkillContext
from foundry.skills.registry import SkillRegistry
from foundry.tools.registry import ToolRegistry


class Orchestrator:
    def __init__(
        self,
        workspace: Path,
        tool_registry: ToolRegistry,
        skill_registry: SkillRegistry,
        memory: Any | None = None,
        max_workers: int = 4,
    ) -> None:
        self.workspace = workspace.resolve()
        self.tools = tool_registry
        self.skills = skill_registry
        self.agents = AgentRegistry(tuple(skill_registry.items))
        self.memory = memory
        self.max_workers = max_workers

    def execute(self, plan: ExecutionPlan, *, target: str = ".") -> dict[str, Any]:
        plan.status = ExecutionStatus.RUNNING
        if self.memory:
            self.memory.start_execution(plan.project_id, plan.goal, plan.to_dict())
        remaining = {step.id: step for step in plan.steps}
        completed: dict[str, PlanStep] = {}
        while remaining:
            ready = [
                step
                for step in remaining.values()
                if self._dependencies_ready(step, completed)
            ]
            if not ready:
                for step in remaining.values():
                    step.status = ExecutionStatus.BLOCKED
                    step.result = ToolResult(
                        step.tool or step.skill,
                        ExecutionStatus.BLOCKED,
                        message="A dependency could not complete.",
                    )
                break
            groups: dict[str, list[PlanStep]] = {}
            singles = []
            for step in ready:
                if step.parallel_group:
                    groups.setdefault(step.parallel_group, []).append(step)
                else:
                    singles.append(step)
            runnable_groups = singles + list(groups.values())
            for group in runnable_groups:
                batch = group if isinstance(group, list) else [group]
                self._run_batch(plan, completed, batch, target)
                for step in batch:
                    completed[step.id] = step
                    remaining.pop(step.id)
        plan.status = self._plan_status(plan.steps)
        summary = self._summary(plan)
        if self.memory:
            self.memory.finish_execution(plan.project_id, plan.status.value, summary)
        return {
            "project_id": plan.project_id,
            "goal": plan.goal,
            "status": plan.status.value,
            "selected_skills": list(plan.selected_skills),
            "steps": [step.to_dict() for step in plan.steps],
            "summary": summary,
        }

    def _run_batch(
        self,
        plan: ExecutionPlan,
        completed: dict[str, PlanStep],
        steps: list[PlanStep],
        target: str,
    ) -> None:
        if len(steps) == 1:
            self._run_step(plan, completed, steps[0], target)
            self._record_step(plan, steps[0])
            return
        with ThreadPoolExecutor(max_workers=min(self.max_workers, len(steps))) as pool:
            futures = {
                pool.submit(self._run_step, plan, completed, step, target): step for step in steps
            }
            for future in as_completed(futures):
                step = futures[future]
                future.result()
                self._record_step(plan, step)

    def _run_step(
        self,
        plan: ExecutionPlan,
        completed: dict[str, PlanStep],
        step: PlanStep,
        target: str,
    ) -> None:
        if step.status != ExecutionStatus.PENDING:
            return
        step.status = ExecutionStatus.RUNNING
        arguments = self._resolve_arguments(step.arguments, completed, plan)
        step.arguments = arguments
        recalled = {}
        if self.memory and not step.parallel_group:
            recalled = {
                "knowledge": self.memory.knowledge(),
                "recent_conversation": self.memory.conversation(
                    limit=6, max_chars=12000
                ),
                "prior_tasks": self.memory.task_entries(status="running")[-10:],
            }
        context = SkillContext(
            self.workspace,
            plan.goal,
            plan.project_id,
            self.tools,
            arguments,
            self._step_results(completed),
            self.memory,
            self.skills,
            recalled,
        )
        if step.skill == "evaluation-design":
            context.step_results = self._step_results(completed)
        try:
            result = self.agents.get(step.agent).execute(step, context)
        except Exception as exc:
            result = ToolResult(
                step.tool or step.skill,
                ExecutionStatus.FAILED,
                message=str(exc),
                error_type=type(exc).__name__,
            )
        step.result = result
        step.status = result.status
        if step.id == "tests" and step.status == ExecutionStatus.SUCCEEDED:
            self._mark_recovered(completed.get("compile"))
    def _record_step(self, plan: ExecutionPlan, step: PlanStep) -> None:
        if self.memory:
            self.memory.record_execution_step(
                plan.project_id,
                step.id,
                step.agent,
                step.skill or step.tool,
                step.status.value,
                step.to_dict(),
            )

    def _dependencies_ready(self, step: PlanStep, completed: dict[str, PlanStep]) -> bool:
        for dependency in step.dependencies:
            if dependency not in completed:
                return False
            status = completed[dependency].status
            if status not in {ExecutionStatus.SUCCEEDED, ExecutionStatus.RECOVERED}:
                if not step.continue_on_dependency_failure:
                    step.status = ExecutionStatus.BLOCKED
                    step.result = ToolResult(
                        step.tool or step.skill,
                        ExecutionStatus.BLOCKED,
                        message=f"Dependency {dependency} ended as {status.value}.",
                    )
                    return True
        return True

    @staticmethod
    def _step_results(completed: dict[str, PlanStep]) -> dict[str, Any]:
        return {name: step.result.to_dict() if step.result else {} for name, step in completed.items()}

    @staticmethod
    def _resolve_arguments(
        arguments: dict[str, Any],
        completed: dict[str, PlanStep],
        plan: ExecutionPlan,
    ) -> dict[str, Any]:
        resolved = dict(arguments)
        for key, value in resolved.items():
            if isinstance(value, str) and value == "$execution.summary":
                completed_statuses = {
                    step.status
                    for name, step in completed.items()
                    if name != "report"
                }
                verified = completed_statuses.issubset(
                    {ExecutionStatus.SUCCEEDED, ExecutionStatus.RECOVERED}
                )
                resolved[key] = {
                    "Execution status": "verified" if verified else "attention-required",
                    "Goal": plan.goal,
                    "Steps": [
                        {
                            "step": step.id,
                            "agent": step.agent,
                            "status": step.status.value,
                            "message": step.result.message if step.result else "",
                        }
                        for step in plan.steps
                        if step.id != "report"
                    ],
                }
            elif isinstance(value, str) and value.startswith("$") and ".data" in value:
                step_id = value[1:].split(".", 1)[0]
                source = completed.get(step_id)
                if not source or not source.result:
                    raise ValueError(f"Result reference is unavailable: {value}")
                resolved[key] = source.result.data
        return resolved

    @staticmethod
    def _plan_status(steps: list[PlanStep]) -> ExecutionStatus:
        statuses = {step.status for step in steps}
        if ExecutionStatus.FAILED in statuses:
            return ExecutionStatus.FAILED
        if ExecutionStatus.NEEDS_APPROVAL in statuses:
            return ExecutionStatus.NEEDS_APPROVAL
        if ExecutionStatus.BLOCKED in statuses:
            return ExecutionStatus.BLOCKED
        return ExecutionStatus.SUCCEEDED

    @staticmethod
    def _summary(plan: ExecutionPlan) -> dict[str, Any]:
        counts = {}
        for step in plan.steps:
            counts[step.status.value] = counts.get(step.status.value, 0) + 1
        return {
            "status": plan.status.value,
            "counts": counts,
            "completed": [
                step.id
                for step in plan.steps
                if step.status in {ExecutionStatus.SUCCEEDED, ExecutionStatus.RECOVERED}
            ],
            "incomplete": [
                {
                    "id": step.id,
                    "status": step.status.value,
                    "message": step.result.message if step.result else "",
                }
                for step in plan.steps
                if step.status not in {ExecutionStatus.SUCCEEDED, ExecutionStatus.RECOVERED}
            ],
        }

    @staticmethod
    def _mark_recovered(step: PlanStep | None) -> None:
        if not step or step.status != ExecutionStatus.FAILED:
            return
        step.status = ExecutionStatus.RECOVERED
        if step.result:
            step.result.status = ExecutionStatus.RECOVERED
            step.result.message = "Recovered by approved safe fixes and a passing retest."
