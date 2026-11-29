"""Validate evals/golden_dataset.json against the real chat-agent tools.

Run from the repo root:

    python evals/validate_dataset.py
"""

from __future__ import annotations

import inspect
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, get_args

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pydantic import BaseModel  # noqa: E402

import mcp_server.tools  # noqa: E402,F401  (registers every tool)
from app.agent.toolsets import GROUP_TOOLS, PRIVATE_TOOLS  # noqa: E402
from mcp_server.domain.periods import PERIOD_NAMES  # noqa: E402
from mcp_server.tools.registry import SPECS  # noqa: E402

DATASET = Path(__file__).with_name("golden_dataset.json")

PERIOD_RE = re.compile(
    r"^(\d{4}-\d{2}|\d{4}-\d{2}-\d{2}|\d{4}-\d{2}-\d{2}\.\.\d{4}-\d{2}-\d{2})$"
)
SPLIT_VALUES = {"equal", "exact"}
KIND_VALUES = {
    "respond_to_user": {"greeting", "help", "clarify", "off_topic"},
    "split_expense": {"one_off", "group"},
}


def nested_model(annotation: Any) -> type[BaseModel] | None:
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return annotation
    for arg in get_args(annotation):
        found = nested_model(arg)
        if found:
            return found
    return None


def walk(node: Any, key_path: str = ""):
    """Yield (key, value) for every mapping entry, recursively."""
    if isinstance(node, dict):
        for key, value in node.items():
            path = f"{key_path}.{key}" if key_path else key
            yield key, value, path
            yield from walk(value, path)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk(value, f"{key_path}[{index}]")


def check_args(tool: str, args: dict, errors: list[str], case_id: str) -> None:
    fn = SPECS[tool].fn
    params = {
        name: param
        for name, param in inspect.signature(fn).parameters.items()
        if name != "call"
    }

    for key, value in args.items():
        if key not in params:
            errors.append(f"{case_id}: {tool} has no argument '{key}'")
            continue

        model = nested_model(params[key].annotation)
        if model and isinstance(value, list):
            allowed = set(model.model_fields)
            for index, item in enumerate(value):
                if not isinstance(item, dict):
                    continue
                for item_key in item:
                    if item_key not in allowed:
                        errors.append(
                            f"{case_id}: {tool}.{key}[{index}] has no field '{item_key}'"
                        )


def main() -> int:
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    cases = data["cases"]
    allowed_tools = set(PRIVATE_TOOLS) | set(GROUP_TOOLS)
    errors: list[str] = []
    seen: set[str] = set()
    expected_counts: Counter[str] = Counter()
    referenced: Counter[str] = Counter()

    for case in cases:
        case_id = case.get("id", "<missing-id>")
        if case_id in seen:
            errors.append(f"{case_id}: duplicate id")
        seen.add(case_id)

        if case.get("surface") == "chat_group":
            allowed_here = set(GROUP_TOOLS)
        else:
            allowed_here = set(PRIVATE_TOOLS)

        expected = [call["name"] for call in case["expect"].get("tool_calls", [])]
        forbidden = case["expect"].get("forbidden_tools", [])

        for tool in expected + forbidden:
            referenced[tool] += 1
        for tool in expected:
            expected_counts[tool] += 1

        for tool in expected:
            if tool not in allowed_tools:
                errors.append(f"{case_id}: unknown expected tool '{tool}'")
            elif tool not in allowed_here:
                errors.append(
                    f"{case_id}: tool '{tool}' is not allowed on this surface"
                )

        for tool in forbidden:
            if tool not in allowed_tools:
                errors.append(f"{case_id}: unknown forbidden tool '{tool}'")

        overlap = set(expected) & set(forbidden)
        for tool in sorted(overlap):
            errors.append(f"{case_id}: tool '{tool}' is both expected and forbidden")

        for call in case["expect"].get("tool_calls", []):
            tool = call["name"]
            if tool not in SPECS:
                continue
            check_args(tool, call.get("args", {}), errors, case_id)

            for key, value, path in walk(call.get("args", {})):
                if key == "period" and value is not None:
                    if value not in PERIOD_NAMES and not PERIOD_RE.match(str(value)):
                        errors.append(f"{case_id}: invalid period {value!r} at {path}")
                elif key == "split" and value is not None and value not in SPLIT_VALUES:
                    errors.append(f"{case_id}: invalid split {value!r} at {path}")
                elif key == "kind" and value is not None:
                    allowed = KIND_VALUES.get(tool)
                    if allowed and value not in allowed:
                        errors.append(f"{case_id}: invalid kind {value!r} at {path}")

    zero_expected = sorted(allowed_tools - set(expected_counts))
    zero_any = sorted(allowed_tools - set(referenced))

    print(f"cases: {len(cases)}")
    print(f"unique ids: {len(seen)}")
    print(f"tools referenced (expected): {len(expected_counts)}/{len(allowed_tools)}")
    print("tools with zero expected cases:", ", ".join(zero_expected) or "(none)")
    print("tools with zero references:", ", ".join(zero_any) or "(none)")

    if errors:
        print(f"\nFAIL: {len(errors)} issue(s)")
        for error in errors:
            print(" -", error)
        return 1

    print("\nOK: dataset is valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
