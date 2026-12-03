from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from foundry.core.orchestrator import Orchestrator
from foundry.core.planner import Planner
from foundry.core.registry import Registry
from foundry.core.safety import WorkspacePolicy
from foundry.core.types import ExecutionPlan, ExecutionStatus, PlanStep
from foundry.memory import SQLiteStateStore
from foundry.runtime import FoundryRuntime
from foundry.skills.registry import SkillRegistry
from foundry.tools.registry import ToolRegistry


class CorePlatformTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "registries").mkdir()
        skills = [
            {"id": "enterprise-discovery", "triggers": ["discover", "java"]},
            {"id": "business-analysis", "triggers": ["business"]},
            {"id": "system-design", "triggers": ["architecture", "system"]},
            {"id": "security-review", "triggers": ["security"]},
            {"id": "evaluation-design", "triggers": ["evaluate"]},
        ]
        (self.root / "registries" / "skills.json").write_text(
            json.dumps({"items": skills}), encoding="utf-8"
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_planner_selects_java_specialist_and_decomposes_build(self) -> None:
        plan = Planner(Registry(self.root)).plan(
            "Analyze my Java project and identify compilation errors", "."
        )
        self.assertIn("enterprise-discovery", plan.selected_skills)
        self.assertIn("java-specialist", [step.agent for step in plan.steps])
        self.assertIn("java.maven", [step.tool for step in plan.steps])
        self.assertIn("evaluation-design", [step.skill for step in plan.steps])

    def test_tools_validate_workspace_and_require_write_approval(self) -> None:
        policy = WorkspacePolicy(self.root)
        tools = ToolRegistry(policy)
        (self.root / "hello.txt").write_text("hello", encoding="utf-8")
        read = tools.execute("filesystem.read", {"path": "hello.txt"})
        self.assertEqual(read.status, ExecutionStatus.SUCCEEDED)
        outside = tools.execute("filesystem.read", {"path": str(self.root.parent)})
        self.assertEqual(outside.status, ExecutionStatus.FAILED)
        write = tools.execute(
            "filesystem.write", {"path": "new.txt", "content": "new", "overwrite": False}
        )
        self.assertEqual(write.status, ExecutionStatus.NEEDS_APPROVAL)

    def test_untrusted_absolute_executable_is_rejected(self) -> None:
        outside_directory = self.root.parent / f"{self.root.name}-outside"
        outside_directory.mkdir()
        outside = outside_directory / "mvn.cmd"
        outside.write_text("@echo off\nexit /b 0\n", encoding="utf-8")
        try:
            result = ToolRegistry(
                WorkspacePolicy(
                    self.root,
                    allow_command=True,
                    allow_write=True,
                    allow_network=True,
                    allow_external_write=True,
                )
            ).execute("command.run", {"command": [str(outside)]})
            self.assertEqual(ExecutionStatus.FAILED, result.status)
        finally:
            outside.unlink(missing_ok=True)
            outside_directory.rmdir()

    def test_build_tools_require_write_and_network_approval(self) -> None:
        result = ToolRegistry(
            WorkspacePolicy(self.root, allow_command=True)
        ).execute("java.maven", {"cwd": ".", "goal": "compile"})
        self.assertEqual(ExecutionStatus.NEEDS_APPROVAL, result.status)

    def test_safe_java_fixes_add_import_with_backup(self) -> None:
        project = self.root / "java"
        source = project / "src" / "App.java"
        source.parent.mkdir(parents=True)
        source.write_text("package example;\nclass App { List<String> names; }\n", encoding="utf-8")
        policy = WorkspacePolicy(self.root, allow_write=True)
        result = ToolRegistry(policy).execute(
            "java.apply_safe_fixes",
            {
                "path": "java",
                "build_output": "cannot find symbol: class List",
            },
        )
        self.assertEqual(result.status, ExecutionStatus.SUCCEEDED)
        self.assertIn("import java.util.List;", source.read_text(encoding="utf-8"))
        self.assertTrue(result.data["changed"][0]["backup"])

    def test_generic_orchestration_executes_discovery_evaluation_and_report(self) -> None:
        (self.root / "README.md").write_text(
            "# Goal\nThe manager must approve the request.\n", encoding="utf-8"
        )
        policy = WorkspacePolicy(self.root, allow_write=True)
        plan = Planner(Registry(self.root)).plan("Evaluate this system", ".")
        orchestrator = Orchestrator(self.root, ToolRegistry(policy), SkillRegistry())
        result = orchestrator.execute(plan)
        self.assertEqual(result["status"], "succeeded")
        self.assertTrue((self.root / ".runtime" / "reports").exists())
        self.assertIn("report", [step["id"] for step in result["steps"]])

    def test_all_executable_skills_are_discoverable(self) -> None:
        registered = set(SkillRegistry().items)
        expected = {
            "enterprise-discovery",
            "business-analysis",
            "workflow-mining",
            "knowledge-graph-design",
            "agent-design",
            "system-design",
            "integration-design",
            "api-design",
            "database-design",
            "security-review",
            "evaluation-design",
            "deployment-design",
            "monitoring-design",
            "industry-research",
        }
        self.assertEqual(registered, expected)

    def test_parallel_execution_persists_from_orchestrator_thread(self) -> None:
        (self.root / "a").mkdir()
        (self.root / "b").mkdir()
        plan = ExecutionPlan(
            "parallel-test",
            "Inspect two folders",
            ("enterprise-discovery",),
            [
                PlanStep(
                    "list-a",
                    "discovery-agent",
                    "",
                    "filesystem.list",
                    "List A",
                    {"path": "a"},
                    parallel_group="inspection",
                ),
                PlanStep(
                    "list-b",
                    "discovery-agent",
                    "",
                    "filesystem.list",
                    "List B",
                    {"path": "b"},
                    parallel_group="inspection",
                ),
            ],
        )
        store = SQLiteStateStore(self.root / ".runtime" / "state.sqlite3", "parallel-test")
        try:
            orchestrator = Orchestrator(
                self.root,
                ToolRegistry(WorkspacePolicy(self.root)),
                SkillRegistry(),
                store,
            )
            result = orchestrator.execute(plan)
            self.assertEqual("succeeded", result["status"])
            self.assertEqual(2, len(store.steps("parallel-test")))
        finally:
            store.close()

    def test_repository_registries_match_real_implementations(self) -> None:
        root = Path(__file__).resolve().parents[1]
        runtime = FoundryRuntime(root, WorkspacePolicy(root))
        validation = runtime.validate_registries()
        self.assertTrue(validation["valid"], validation)
        self.assertEqual(14, len(runtime.skills.items))
        self.assertEqual(20, len(runtime.tools.items))


if __name__ == "__main__":
    unittest.main()
