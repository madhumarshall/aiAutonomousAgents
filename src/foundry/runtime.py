from __future__ import annotations

import json
from importlib import import_module
from pathlib import Path
from typing import Any

from foundry.core.orchestrator import Orchestrator
from foundry.core.planner import Planner
from foundry.core.registry import Registry
from foundry.core.safety import WorkspacePolicy
from foundry.core.types import ExecutionPlan, Permission
from foundry.memory import SQLiteStateStore
from foundry.models import ModelProvider, ModelRequest, create_provider
from foundry.skills.registry import SkillRegistry
from foundry.tools.registry import ToolRegistry


class FoundryRuntime:
    def __init__(self, workspace: Path, policy: WorkspacePolicy) -> None:
        self.workspace = workspace.resolve()
        self.policy = policy
        self.registry = Registry(self.workspace)
        self.tools = ToolRegistry(policy)
        self.skills = SkillRegistry()
        self.planner = Planner(self.registry)

    def validate_registries(self) -> dict[str, Any]:
        tool_metadata = self.registry.tools()
        skill_metadata = self.registry.skills()
        registered_tools = set(tool_metadata)
        implemented_tools = set(self.tools.items)
        registered_skills = set(skill_metadata)
        implemented_skills = set(self.skills.items)
        mismatches = []
        for item_id, metadata in tool_metadata.items():
            implementation = str(metadata.get("implementation", ""))
            if item_id not in implemented_tools or not self._implementation_exists(implementation):
                mismatches.append(f"tool:{item_id}")
                continue
            expected = {str(value) for value in metadata.get("permissions", [])}
            actual = set(self.tools.items[item_id].contract.to_dict()["permissions"])
            if expected != actual:
                mismatches.append(f"tool-permissions:{item_id}")
        for item_id, metadata in skill_metadata.items():
            implementation = str(metadata.get("implementation", ""))
            if item_id not in implemented_skills or not self._implementation_exists(implementation):
                mismatches.append(f"skill:{item_id}")
        return {
            "missing_tool_implementations": sorted(registered_tools - implemented_tools),
            "unregistered_tools": sorted(implemented_tools - registered_tools),
            "missing_skill_implementations": sorted(
                registered_skills - implemented_skills
            ),
            "unregistered_skills": sorted(implemented_skills - registered_skills),
            "contract_mismatches": sorted(mismatches),
            "valid": registered_tools == implemented_tools
            and registered_skills == implemented_skills
            and not mismatches,
        }

    @staticmethod
    def _implementation_exists(qualified_name: str) -> bool:
        try:
            module_name, class_name = qualified_name.rsplit(".", 1)
            return isinstance(getattr(import_module(module_name), class_name), type)
        except (ImportError, AttributeError, ValueError):
            return False

    def plan(
        self,
        task: str,
        target: str = ".",
        *,
        url: str | None = None,
        apply_fixes: bool = False,
        project_id: str | None = None,
    ) -> ExecutionPlan:
        plan = self.planner.plan(task, target, url=url, apply_fixes=apply_fixes)
        if project_id:
            plan.project_id = project_id
            for step in plan.steps:
                if step.tool == "report.generate":
                    step.arguments["path"] = f".runtime/reports/{project_id}.md"
        return plan

    def run(
        self,
        task: str,
        target: str = ".",
        *,
        url: str | None = None,
        apply_fixes: bool = False,
        project_id: str | None = None,
        provider: str | ModelProvider | None = None,
        model: str | None = None,
    ) -> dict[str, Any]:
        validation = self.validate_registries()
        if not validation["valid"]:
            raise RuntimeError(f"Registry validation failed: {validation}")
        plan = self.plan(
            task,
            target,
            url=url,
            apply_fixes=apply_fixes,
            project_id=project_id,
        )
        store = SQLiteStateStore(self.workspace / ".runtime" / "state.sqlite3", plan.project_id)
        try:
            store.append_message("user", task, {"target": target})
            if provider:
                selected = self._select_with_model(
                    task, target, plan, provider, model, store
                )
                plan.selected_skills = selected
                store.put_knowledge(
                    "model-task-interpretation",
                    json.dumps(
                        {
                            "selected_skills": list(selected),
                            "provider": provider if isinstance(provider, str) else provider.name,
                            "model": model,
                        }
                    ),
                )
            orchestrator = Orchestrator(
                self.workspace, self.tools, self.skills, store
            )
            result = orchestrator.execute(plan, target=target)
            store.append_message(
                "assistant",
                json.dumps(result["summary"], ensure_ascii=False),
                {"execution_id": plan.project_id},
            )
            return result
        finally:
            store.close()

    def _select_with_model(
        self,
        task: str,
        target: str,
        plan: ExecutionPlan,
        provider: str | ModelProvider,
        model: str | None,
        store: SQLiteStateStore,
    ) -> tuple[str, ...]:
        config_path = self.workspace / "config" / "providers.json"
        adapter = (
            create_provider(
                provider,
                **({"model": model} if model else {}),
                **({"config_path": config_path} if config_path.exists() else {}),
            )
            if isinstance(provider, str)
            else provider
        )
        self.policy.authorize(
            (Permission.NETWORK,),
            f"use model provider {adapter.name}",
        )
        available = sorted(self.skills.items)
        system = (
            "You are selecting enterprise agent skills. Return JSON only with "
            '{"skills":["skill-id"]}. Choose at most four registered skills, '
            "prefer evidence-first execution, and never invent a skill."
        )
        recent = store.conversation(limit=8, max_chars=adapter.config.context_char_limit // 2)
        messages = [
            {"role": str(item["role"]), "content": str(item["content"])}
            for item in recent
            if item["role"] in {"user", "assistant"}
        ]
        messages.append(
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "task": task,
                        "target": target,
                        "available_skills": available,
                        "deterministic_selection": list(plan.selected_skills),
                    }
                ),
            }
        )
        response = adapter.complete(
            ModelRequest(
                messages=messages,
                model=model,
                system=system,
                temperature=0,
                max_output_tokens=500,
            )
        )
        store.record_history(
            "model_select_skills",
            "provider",
            response.provider,
            "succeeded",
            {
                "model": response.model,
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.total_tokens,
                },
            },
        )
        try:
            decoded = json.loads(response.text)
            selected = tuple(
                skill
                for skill in decoded.get("skills", ())
                if skill in self.skills.items
            )
        except json.JSONDecodeError as exc:
            raise RuntimeError("Provider returned an invalid skill-selection document") from exc
        return selected[:4] or plan.selected_skills

    def history(self, project_id: str, limit: int = 100) -> list[dict[str, Any]]:
        store = SQLiteStateStore(
            self.workspace / ".runtime" / "state.sqlite3", project_id
        )
        try:
            return store.history(limit)
        finally:
            store.close()
