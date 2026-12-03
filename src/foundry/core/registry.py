from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from foundry.core.types import ValidationError


class Registry:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.path = self.root / "registries"

    def load(self, name: str) -> dict[str, Any]:
        if not name.replace("-", "").isalnum():
            raise ValidationError("Invalid registry name")
        path = self.path / f"{name}.json"
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise ValidationError(f"Registry is missing: {name}") from exc
        except json.JSONDecodeError as exc:
            raise ValidationError(f"Registry is invalid: {name}: {exc}") from exc

    def item_map(self, name: str) -> dict[str, dict[str, Any]]:
        data = self.load(name)
        return {item["id"]: item for item in data.get("items", [])}

    def skills(self) -> dict[str, dict[str, Any]]:
        return self.item_map("skills")

    def tools(self) -> dict[str, dict[str, Any]]:
        return self.item_map("tools")

    def mcps(self) -> dict[str, dict[str, Any]]:
        return self.item_map("mcps")
