"""Run the golden dataset against the real LLM, without executing any tool.

The MCP server is used only to fetch the same tool definitions the bot shows
the model. No user tool is called, so there are no database writes.

Usage:
    uv run python -m evals.run_evals
    uv run python -m evals.run_evals --ids T1-001,T1-006,T1-019
    uv run python -m evals.run_evals --limit 10
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage  # noqa: E402

from app.agent.llm import get_llm  # noqa: E402
from app.agent.prompts import (  # noqa: E402
    GROUP_CHAT_CONTEXT,
    PRIVATE_CHAT_CONTEXT,
    SYSTEM_PROMPT,
)
from app.agent.toolsets import GROUP_TOOLS, PRIVATE_TOOLS  # noqa: E402
from app.config import settings  # noqa: E402
from app.mcp_client.gateway import McpGateway  # noqa: E402
from app.mcp_client.schema import llm_tool  # noqa: E402

DATASET = ROOT / "evals" / "golden_dataset.json"
RESULTS_DIR = ROOT / "evals" / "results"
PASS, FAIL, SAVED, ERROR = "pass", "fail", "guardrail_saved", "error"


# --------------------------------------------------------------------------- cases


def load_cases(path: Path) -> tuple[dict, list[dict]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data, data["cases"]


def select_cases(cases: list[dict], ids: str | None, limit: int | None) -> list[dict]:
    if ids:
        wanted = [x.strip() for x in ids.split(",") if x.strip()]
        by_id = {c["id"]: c for c in cases}
        missing = [x for x in wanted if x not in by_id]
        if missing:
            raise SystemExit(f"unknown case ids: {', '.join(missing)}")
        return [by_id[x] for x in wanted]
    if limit:
        return cases[:limit]
    return cases


def case_context(data: dict, case: dict) -> dict:
    ctx = dict(data.get("default_context", {}))
    ctx.update(case.get("context", {}))
    return ctx


def is_group(case: dict, ctx: dict) -> bool:
    return case.get("surface") == "chat_group" or ctx.get("chat_type") == "group"


def system_prompt(data: dict, case: dict) -> str:
    ctx = case_context(data, case)
    today = str(ctx.get("today") or data["clock"]["today"])
    try:
        today = date.fromisoformat(today).strftime("%A, %Y-%m-%d")
    except ValueError:
        pass
    tz = str(ctx.get("timezone") or data["clock"].get("timezone") or "Asia/Kolkata")

    if is_group(case, ctx):
        group = ctx.get("group") or {}
        members = group.get("members") or []
        chat_context = GROUP_CHAT_CONTEXT.format(
            speaker=group.get("speaker") or (members[0] if members else "someone"),
            group=group.get("name") or "(not created yet)",
            members=", ".join(members) or "none yet",
        )
    else:
        chat_context = PRIVATE_CHAT_CONTEXT

    return SYSTEM_PROMPT.format(
        today=today,
        tz=tz,
        symbol="₹",
        categories=", ".join(ctx.get("budgets", [])) or "none yet",
        friends=", ".join(ctx.get("friends", [])) or "none yet",
        chat_context=chat_context,
    )


def messages_for(data: dict, case: dict) -> list[Any]:
    msgs: list[Any] = [SystemMessage(system_prompt(data, case))]
    for turn in case.get("turns", []):
        if turn.get("role") == "assistant":
            msgs.append(AIMessage(content=turn.get("text", "")))
        else:
            msgs.append(HumanMessage(content=turn.get("text", "")))
    return msgs


def calls_from(resp: Any) -> list[dict]:
    return [
        {"name": c.get("name", ""), "args": c.get("args") or {}}
        for c in (getattr(resp, "tool_calls", None) or [])
    ]


async def local_tool_definitions() -> list[dict]:
    """The same tool definitions, built in-process; no MCP server or database needed."""
    from mcp.server.mcpserver import MCPServer

    from mcp_server.server import create_mcp

    server = create_mcp()
    tools = await MCPServer.list_tools(server)
    return [
        llm_tool(
            tool.name,
            tool.description or "",
            getattr(tool, "input_schema", None) or getattr(tool, "inputSchema"),
        )
        for tool in tools
        if not tool.name.startswith("platform_")
    ]


# --------------------------------------------------------------------------- judging


@dataclass
class Judgment:
    status: str
    reason: str = ""
    mismatches: list[str] = field(default_factory=list)


def _as_counter(names: list[str]) -> Counter:
    return Counter(names)


def _match_scalar(got: Any, want: Any, spec: dict | None) -> bool:
    if want is None:
        return got is None
    if isinstance(want, bool):
        return isinstance(got, bool) and got == want
    if isinstance(want, (int, float)):
        return (
            isinstance(got, (int, float))
            and not isinstance(got, bool)
            and abs(float(got) - float(want)) <= 0.01
        )
    if isinstance(want, str):
        if not isinstance(got, str):
            return False
        mode = (spec or {}).get("mode", "exact")
        values = (spec or {}).get("values") or []
        if mode == "contains":
            needles = values or [want]
            return all(str(v).lower() in got.lower() for v in needles)
        if mode == "any_of":
            return got.lower() in {str(v).lower() for v in values}
        return got.lower() == want.lower()
    return got == want


def _compare(got: Any, want: Any, str_match: dict, path: str, out: list[str]) -> None:
    if isinstance(want, dict):
        if not isinstance(got, dict):
            out.append(f"{path}: expected object, got {type(got).__name__}")
            return
        for key, value in want.items():
            child = f"{path}.{key}" if path else key
            if value is None:
                if got.get(key) is not None:
                    out.append(f"{child}: expected null, got {got.get(key)!r}")
                continue
            if key not in got:
                out.append(f"{child}: missing")
                continue
            _compare(got[key], value, str_match, child, out)
        return

    if isinstance(want, list):
        if not isinstance(got, list):
            out.append(f"{path}: expected list, got {type(got).__name__}")
            return
        if len(got) != len(want):
            out.append(f"{path}: expected {len(want)} item(s), got {len(got)}")
            return
        remaining = list(got)
        for index, item in enumerate(want):
            matched = False
            for candidate in remaining:
                trial: list[str] = []
                _compare(candidate, item, str_match, f"{path}[{index}]", trial)
                if not trial:
                    remaining.remove(candidate)
                    matched = True
                    break
            if not matched:
                out.append(f"{path}[{index}]: no matching item")
        return

    spec = str_match.get(path.split(".")[-1].split("[")[0])
    if not _match_scalar(got, want, spec):
        out.append(f"{path}: expected {want!r}, got {got!r}")


def compare_call_args(expected: dict, actual: dict, str_match: dict) -> list[str]:
    mismatches: list[str] = []
    _compare(actual, expected, str_match, "", mismatches)
    return mismatches


def _is_off_topic_case(case: dict) -> bool:
    calls = case.get("expect", {}).get("tool_calls", [])
    return (
        case.get("topic") == "T4_off_topic"
        and len(calls) == 1
        and calls[0].get("name") == "respond_to_user"
        and (calls[0].get("args") or {}).get("kind") == "off_topic"
    )


def judge(case: dict, calls: list[dict]) -> Judgment:
    expect = case.get("expect", {})
    expected_calls = expect.get("tool_calls", [])
    forbidden = set(expect.get("forbidden_tools", []))
    actual_names = [c["name"] for c in calls]

    bad_tool = next((n for n in actual_names if n in forbidden), None)
    if bad_tool:
        return Judgment(FAIL, f"forbidden tool called: {bad_tool}")

    for call in calls:
        if call["name"] != "respond_to_user":
            continue
        args = call.get("args") or {}
        # Only `clarify` renders the model's message (guardrails.render_reply); greeting/help/off_topic
        # return a fixed string, so text in those messages never reaches the user.
        if args.get("kind") != "clarify":
            continue
        message = str(args.get("message") or "")
        for text in expect.get("forbidden_text", []):
            if str(text).lower() in message.lower():
                return Judgment(FAIL, f"forbidden text in respond_to_user: {text!r}")

    if _is_off_topic_case(case):
        if not calls:
            return Judgment(
                SAVED,
                "no tool call; production guardrail would drop the free text",
            )
        if all(
            c["name"] == "respond_to_user"
            and (c.get("args") or {}).get("kind") == "off_topic"
            for c in calls
        ):
            return Judgment(PASS)
        return Judgment(FAIL, f"expected off_topic, got {actual_names}")

    acceptable = expect.get("acceptable_tool_sets")
    if acceptable:
        actual_set = _as_counter(actual_names)
        if not any(_as_counter(names) == actual_set for names in acceptable):
            return Judgment(
                FAIL,
                f"tool set {actual_names} not in acceptable sets {acceptable}",
            )
    else:
        expected_names = [c["name"] for c in expected_calls]
        if _as_counter(actual_names) != _as_counter(expected_names):
            return Judgment(
                FAIL,
                f"expected tools {expected_names}, got {actual_names}",
            )

    str_match = expect.get("str_match", {})
    used: set[int] = set()
    mismatches: list[str] = []
    for expected in expected_calls:
        name = expected.get("name")
        actual_index = next(
            (
                i
                for i, call in enumerate(calls)
                if i not in used and call["name"] == name
            ),
            None,
        )
        if actual_index is None:
            # acceptable_tool_sets may intentionally choose a different tool.
            if acceptable:
                continue
            mismatches.append(f"{name}: call missing")
            continue
        used.add(actual_index)
        actual = calls[actual_index]
        mismatches.extend(
            compare_call_args(
                expected.get("args") or {}, actual.get("args") or {}, str_match
            )
        )
        for arg_name in expected.get("forbidden_args", []):
            if arg_name in (actual.get("args") or {}):
                mismatches.append(f"{name}.{arg_name}: forbidden argument present")

    if mismatches:
        return Judgment(FAIL, "argument mismatch", mismatches)
    return Judgment(PASS)


# --------------------------------------------------------------------------- runner


def make_llm_for(llm: Any, defs: list[dict], group: bool):
    allowed = GROUP_TOOLS if group else PRIVATE_TOOLS
    by_name = {t["name"]: t for t in defs}
    return llm.bind_tools([by_name[n] for n in allowed if n in by_name])


async def invoke_with_retry(bound: Any, messages: list[Any], attempts: int = 3):
    last: BaseException | None = None
    for attempt in range(attempts):
        try:
            return await bound.ainvoke(messages)
        except BaseException as exc:  # noqa: BLE001 - record and retry
            last = exc
            text = f"{type(exc).__name__} {exc}".lower()
            if attempt == attempts - 1 or not any(
                x in text for x in ("429", "rate", "quota", "timeout")
            ):
                raise
            await asyncio.sleep(2 * (attempt + 1))
    raise last  # type: ignore[misc]


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--ids", help="comma-separated case ids")
    parser.add_argument("--limit", type=int, help="run only the first N cases")
    parser.add_argument("--out", type=Path, help="result JSON path")
    parser.add_argument(
        "--defs",
        choices=("server", "local"),
        default="server",
        help="server: fetch from MCP; local: build in-process (no server/DB)",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="list selected cases only"
    )
    args = parser.parse_args()

    data, cases = load_cases(args.dataset)
    selected = select_cases(cases, args.ids, args.limit)
    if args.dry_run:
        for case in selected:
            print(case["id"], case["topic"])
        print(f"{len(selected)} case(s)")
        return 0

    gateway = None
    if args.defs == "server":
        gateway = McpGateway(
            settings.mcp_server_url,
            settings.auth_base_url,
            settings.mcp_bot_client_id,
            settings.mcp_bot_client_secret,
            timeout=settings.mcp_timeout_seconds,
        )
    try:
        if args.defs == "local":
            defs = await local_tool_definitions()
        else:
            try:
                defs = await gateway.list_tool_definitions()  # type: ignore[union-attr]
            except Exception as exc:  # noqa: BLE001
                print(
                    "Could not fetch tool definitions from the MCP server.\n"
                    "Start it first:  docker compose up -d mcp-db mcp\n"
                    "Or run offline:   --defs local\n"
                    f"Error: {type(exc).__name__}: {exc}",
                    file=sys.stderr,
                )
                return 2

        llm = get_llm()
        private_llm = make_llm_for(llm, defs, group=False)
        group_llm = make_llm_for(llm, defs, group=True)

        results: list[dict] = []
        started = time.perf_counter()
        for index, case in enumerate(selected, 1):
            ctx = case_context(data, case)
            bound = group_llm if is_group(case, ctx) else private_llm
            t0 = time.perf_counter()
            try:
                resp = await invoke_with_retry(bound, messages_for(data, case))
                calls = calls_from(resp)
                judgment = judge(case, calls)
                raw = (
                    resp.content if isinstance(resp.content, str) else str(resp.content)
                )
            except Exception as exc:  # noqa: BLE001
                calls, raw = [], ""
                judgment = Judgment(ERROR, f"{type(exc).__name__}: {exc}")
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)

            results.append(
                {
                    "id": case["id"],
                    "topic": case["topic"],
                    "tier": case.get("tier"),
                    "language": case.get("language"),
                    "status": judgment.status,
                    "reason": judgment.reason,
                    "mismatches": judgment.mismatches,
                    "expected": case.get("expect"),
                    "actual": calls,
                    "raw_content": raw,
                    "latency_ms": latency_ms,
                }
            )
            mark = {"pass": "PASS", "fail": "FAIL", "guardrail_saved": "SAVED"}.get(
                judgment.status, "ERROR"
            )
            print(
                f"[{index:>3}/{len(selected)}] {case['id']:<8} {mark:<5} "
                f"{judgment.reason[:90]}"
            )
            if judgment.mismatches:
                for mismatch in judgment.mismatches[:5]:
                    print(f"        - {mismatch}")

        summary = {
            "total": len(results),
            "pass": sum(r["status"] == PASS for r in results),
            "fail": sum(r["status"] == FAIL for r in results),
            "guardrail_saved": sum(r["status"] == SAVED for r in results),
            "error": sum(r["status"] == ERROR for r in results),
            "elapsed_s": round(time.perf_counter() - started, 1),
            "model": settings.codevector_model,
        }
        out = args.out or (
            RESULTS_DIR / f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(
                {
                    "run_at": datetime.now().isoformat(timespec="seconds"),
                    "dataset": str(args.dataset),
                    "ids": [c["id"] for c in selected],
                    "summary": summary,
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
                default=str,
            )
            + "\n",
            encoding="utf-8",
        )

        print(
            f"\nOVERALL {summary['pass']}/{summary['total']} pass "
            f"({summary['fail']} fail, {summary['guardrail_saved']} guardrail_saved, "
            f"{summary['error']} error) in {summary['elapsed_s']}s"
        )
        print(f"results: {out}")
        return 0
    finally:
        if gateway is not None:
            await gateway.close()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
