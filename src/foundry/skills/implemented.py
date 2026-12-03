from __future__ import annotations

import json
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from foundry.skills.base import ExecutableSkill, SkillContext

IGNORED = {".git", ".venv", "__pycache__", ".runtime", "dist", "build", "target"}
TEXT_SUFFIXES = {
    ".md",
    ".txt",
    ".java",
    ".py",
    ".js",
    ".ts",
    ".json",
    ".yaml",
    ".yml",
    ".xml",
    ".sql",
    ".tf",
    ".properties",
    ".csv",
}


def target_path(context: SkillContext) -> Path:
    return context.tools.items["filesystem.list"].policy.resolve_read(
        str(context.arguments.get("path", "."))
    )


def files_under(root: Path) -> list[Path]:
    if root.is_file():
        return [root]
    return [
        path
        for path in sorted(root.rglob("*"))
        if path.is_file() and not IGNORED.intersection(path.parts)
    ]


def read_excerpt(path: Path, limit: int = 120_000) -> str:
    if not path.is_file() or path.stat().st_size > limit or path.suffix.lower() not in TEXT_SUFFIXES:
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


class EnterpriseDiscovery(ExecutableSkill):
    name = "enterprise-discovery"
    purpose = "Inventory evidence, systems, constraints and missing information."
    required_inputs = ("task",)
    dependencies = ("filesystem.list", "filesystem.read", "java.analyze")

    def execute(self, context: SkillContext) -> dict[str, Any]:
        root = target_path(context)
        files = files_under(root)
        formats = Counter(path.suffix.lower().lstrip(".") or "unknown" for path in files)
        java_count = formats.get("java", 0)
        gaps = []
        if not files:
            gaps.append("No evidence artifacts are available.")
        if java_count and not any(path.name in {"pom.xml", "build.gradle", "build.gradle.kts"} for path in files):
            gaps.append("Java source exists without a detectable Maven or Gradle build.")
        return {
            "scope": str(root),
            "artifact_count": len(files),
            "format_counts": dict(formats),
            "systems": self._systems(files),
            "constraints": self._constraints(files),
            "gaps": gaps,
            "is_java_project": java_count > 0,
        }

    @staticmethod
    def _systems(files: list[Path]) -> list[dict[str, Any]]:
        systems = []
        for marker in ("pom.xml", "build.gradle", "package.json", "go.mod", "Dockerfile", "Chart.yaml"):
            matches = [str(path) for path in files if path.name == marker]
            if matches:
                systems.append({"type": marker, "evidence": matches})
        return systems

    @staticmethod
    def _constraints(files: list[Path]) -> list[str]:
        constraints = []
        names = {path.name.lower() for path in files}
        if "pom.xml" in names or "build.gradle" in names:
            constraints.append("Java build must remain compatible with the detected build system.")
        if any(path.suffix.lower() in {".tf", ".yaml", ".yml"} for path in files):
            constraints.append("Infrastructure definitions require controlled validation.")
        return constraints


class BusinessAnalysis(ExecutableSkill):
    name = "business-analysis"
    purpose = "Extract goals, actors, rules, policies, and measurable outcomes."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        root = target_path(context)
        corpus = "\n".join(read_excerpt(path) for path in files_under(root) if path.suffix.lower() in TEXT_SUFFIXES)
        actor_terms = re.findall(
            r"\b(customer|candidate|manager|admin|operator|user|employee|approver|system|service)\b",
            corpus,
            flags=re.I,
        )
        rule_lines = [
            line.strip()
            for line in corpus.splitlines()
            if re.search(r"\b(must|shall|cannot|should|required|policy|approved)\b", line, re.I)
        ]
        goals = [line.strip() for line in corpus.splitlines() if re.search(r"\b(goal|outcome|purpose)\b", line, re.I)]
        return {
            "actors": sorted({term.lower() for term in actor_terms}),
            "goals": goals[:25],
            "rules": rule_lines[:50],
            "measures": [line.strip() for line in corpus.splitlines() if re.search(r"\b(SLA|KPI|percent|latency|uptime)\b", line, re.I)][:25],
            "source_count": len(files_under(root)),
        }


class WorkflowMining(ExecutableSkill):
    name = "workflow-mining"
    purpose = "Extract workflow steps, decisions, approvals, and handoffs."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        root = target_path(context)
        steps, approvals, decisions, exceptions = [], [], [], []
        for path in files_under(root):
            text = read_excerpt(path)
            for number, line in enumerate(text.splitlines(), 1):
                stripped = line.strip()
                if re.match(r"^(\d+[\.)]|[-*])\s+", stripped):
                    steps.append({"text": stripped, "source": str(path), "line": number})
                if re.search(r"\bapprove|approval|sign[- ]?off\b", stripped, re.I):
                    approvals.append({"text": stripped, "source": str(path), "line": number})
                if re.search(r"\bif\b|decision|choose|whether", stripped, re.I):
                    decisions.append({"text": stripped, "source": str(path), "line": number})
                if re.search(r"\bexception|reject|fail|rollback|compensat", stripped, re.I):
                    exceptions.append({"text": stripped, "source": str(path), "line": number})
        return {
            "steps": steps[:100],
            "approvals": approvals[:50],
            "decision_points": decisions[:50],
            "exceptions": exceptions[:50],
        }


class KnowledgeGraphDesign(ExecutableSkill):
    name = "knowledge-graph-design"
    purpose = "Create entities and relationships with provenance."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        discovery = context.step_results.get("discover", {})
        systems = discovery.get("data", {}).get("systems", [])
        root = target_path(context)
        entities = []
        for index, path in enumerate(files_under(root)[:250]):
            entity_type = "system" if path.name in {"pom.xml", "package.json"} else "artifact"
            entities.append({"id": f"artifact-{index}", "type": entity_type, "label": path.name, "path": str(path)})
        relationships = [
            {
                "from": f"artifact-{index}",
                "to": "project",
                "type": "belongs-to",
                "provenance": {"skill": self.name},
            }
            for index in range(min(len(entities), 250))
        ]
        for system in systems:
            entities.append({"id": f"system-{len(entities)}", "type": "system", "label": system["type"]})
        return {"nodes": entities, "edges": relationships, "ontology_version": "1.0"}


class AgentDesign(ExecutableSkill):
    name = "agent-design"
    purpose = "Design bounded agents, responsibilities, state and approval gates."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        task = context.task.lower()
        agents = [
            {
                "id": "coordinator",
                "responsibility": "Plan, select specialists, track dependencies and verify results.",
                "authority": ["read", "plan", "report"],
                "approval": ["write", "command", "network", "external-write"],
            }
        ]
        if "java" in task:
            agents.append(
                {
                    "id": "java-specialist",
                    "responsibility": "Inspect Java build, dependencies, compile errors and tests.",
                    "authority": ["read", "maven", "gradle"],
                    "approval": ["source modification"],
                }
            )
        agents.append(
            {
                "id": "review-specialist",
                "responsibility": "Evaluate security, reliability, governance and final evidence.",
                "authority": ["read", "evaluate", "report"],
                "approval": [],
            }
        )
        return {
            "agents": agents,
            "state_model": ["planned", "running", "needs-approval", "verified", "reported"],
            "failure_policy": ["retry bounded transient failures", "block unsafe operations", "preserve partial evidence"],
        }


class SystemDesign(ExecutableSkill):
    name = "system-design"
    purpose = "Produce a bounded modular system architecture."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        discovery = context.step_results.get("discover", {})
        return {
            "boundaries": [
                {"name": "cli-and-provider-adapters", "responsibility": "Input and model compatibility"},
                {"name": "orchestrator", "responsibility": "Plan, route, execute, recover and verify"},
                {"name": "tool-runtime", "responsibility": "Validated workspace and external operations"},
                {"name": "memory", "responsibility": "Session, task, project and execution continuity"},
                {"name": "evaluation", "responsibility": "Quality gates and final report"},
            ],
            "constraints": discovery.get("data", {}).get("constraints", []),
            "quality_attributes": ["security", "reliability", "maintainability", "observability", "cost"],
        }


class IntegrationDesign(ExecutableSkill):
    name = "integration-design"
    purpose = "Inventory and design integration boundaries, retries and ownership."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        root = target_path(context)
        integrations = []
        for path in files_under(root):
            if path.name in {"pom.xml", "build.gradle", "build.gradle.kts", "package.json", "requirements.txt"}:
                integrations.append({"name": path.name, "kind": "dependency-manifest", "path": str(path)})
            if path.suffix.lower() in {".yaml", ".yml"} and ("docker" in path.name.lower() or "openapi" in path.name.lower()):
                integrations.append({"name": path.name, "kind": "integration-contract", "path": str(path)})
        return {
            "integrations": integrations,
            "policies": {"timeout": True, "bounded_retry": True, "idempotency": True, "correlation": True},
        }


class ApiDesign(ExecutableSkill):
    name = "api-design"
    purpose = "Inspect and evaluate API contracts."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        root = target_path(context)
        contracts = []
        for path in files_under(root):
            if not re.search(r"(openapi|swagger)", path.name, re.I):
                continue
            text = read_excerpt(path)
            contracts.append(
                {
                    "path": str(path),
                    "format": path.suffix.lstrip("."),
                    "contains_security": "securitySchemes" in text or "security:" in text,
                    "contains_errors": "errors" in text.lower() or "4XX" in text,
                    "operation_count": len(re.findall(r"\b(get|post|put|patch|delete):", text, re.I)),
                }
            )
        return {"contracts": contracts, "gaps": ["No API contract found."] if not contracts else []}


class DatabaseDesign(ExecutableSkill):
    name = "database-design"
    purpose = "Inspect schemas, entities, migrations, ownership and migration risk."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        root = target_path(context)
        artifacts = []
        for path in files_under(root):
            if path.suffix.lower() not in {".sql"} and "migration" not in str(path).lower():
                continue
            text = read_excerpt(path)
            artifacts.append(
                {
                    "path": str(path),
                    "creates": len(re.findall(r"\bCREATE\s+TABLE\b", text, re.I)),
                    "alters": len(re.findall(r"\bALTER\s+TABLE\b", text, re.I)),
                    "destructive": bool(re.search(r"\bDROP\s+(TABLE|COLUMN|DATABASE)\b", text, re.I)),
                }
            )
        return {"schema_artifacts": artifacts, "migration_requires_approval": any(item["destructive"] for item in artifacts)}


class SecurityReview(ExecutableSkill):
    name = "security-review"
    purpose = "Identify workspace and design security risks."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        root = target_path(context)
        findings = []
        patterns = (
            ("hardcoded-secret", re.compile(r"(?i)(password|secret|token|api[_-]?key)\s*[:=]\s*[\"'][^\"']{4,}[\"']")),
            ("shell-execution", re.compile(r"\b(shell\s*=\s*True|os\.system\(|subprocess\..*shell)")),
            ("unsafe-deserialization", re.compile(r"\b(pickle\.loads|yaml\.load)\s*\(")),
            ("debug-enabled", re.compile(r"(?i)\bdebug\s*[:=]\s*true\b")),
        )
        for path in files_under(root):
            text = read_excerpt(path)
            for kind, pattern in patterns:
                for match in pattern.finditer(text):
                    line = text.count("\n", 0, match.start()) + 1
                    findings.append({"severity": "high" if kind == "hardcoded-secret" else "medium", "kind": kind, "path": str(path), "line": line})
        return {"findings": findings, "critical_count": sum(item["severity"] == "high" for item in findings)}


class EvaluationDesign(ExecutableSkill):
    name = "evaluation-design"
    purpose = "Evaluate execution and architecture evidence."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        successful = sum(
            1
            for result in context.step_results.values()
            if result.get("status") in {"succeeded", "recovered"}
        )
        failed = sum(
            1
            for result in context.step_results.values()
            if result.get("status") in {"failed", "blocked", "needs-approval"}
        )
        score = 100 if successful + failed == 0 else round(successful / (successful + failed) * 100)
        dimensions = {
            name: {
                "status": "pass" if failed == 0 else "concern",
                "evidence": "execution trace and collected artifacts",
            }
            for name in (
                "security",
                "scalability",
                "reliability",
                "maintainability",
                "cost",
                "observability",
                "enterprise-readiness",
                "governance",
            )
        }
        return {"score": score, "dimensions": dimensions, "readiness": "conditional" if failed else "ready"}


class DeploymentDesign(ExecutableSkill):
    name = "deployment-design"
    purpose = "Inspect deployment artifacts and design a safe rollout."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        root = target_path(context)
        artifacts = []
        for path in files_under(root):
            lower = str(path).lower()
            if path.name in {"Dockerfile", "docker-compose.yml", "docker-compose.yaml"} or lower.endswith(".tf") or path.suffix.lower() in {".yaml", ".yml"}:
                artifacts.append(str(path))
        return {
            "artifacts": artifacts,
            "rollout": ["build", "security scan", "staging canary", "observability check", "production rollout"],
            "rollback": "Retain the previous immutable artifact and configuration version.",
        }


class MonitoringDesign(ExecutableSkill):
    name = "monitoring-design"
    purpose = "Design measurable observability and incident signals."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        root = target_path(context)
        signals = []
        text = "\n".join(read_excerpt(path) for path in files_under(root))
        for name in ("logger", "metric", "trace", "span", "prometheus", "opentelemetry"):
            if re.search(name, text, re.I):
                signals.append(name)
        return {
            "detected_signals": signals,
            "required_slis": ["success rate", "latency", "error rate", "approval wait", "tool failure rate"],
            "alerts": ["sustained workflow failures", "stale task", "unsafe action attempt", "provider timeout rate"],
            "privacy": "Do not record prompts, credentials, payloads or personal data in metrics.",
        }


class IndustryResearch(ExecutableSkill):
    name = "industry-research"
    purpose = "Perform bounded, dated external industry research."

    def execute(self, context: SkillContext) -> dict[str, Any]:
        url = context.arguments.get("url")
        if not url:
            return {
                "status": "blocked",
                "reason": "A specific URL or approved research source is required.",
                "research_requirements": ["publication date", "primary source", "cross-check", "applicability"],
            }
        result = context.tools.execute("api.request", {"url": url, "method": "GET"})
        if result.status.value != "succeeded":
            return {"status": result.status.value, "reason": result.message}
        return {
            "status": "succeeded",
            "url": url,
            "http_status": result.data["status"],
            "excerpt": result.data["body"][:20_000],
            "checked_at": datetime.now(UTC).isoformat(),
        }
