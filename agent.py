"""Northwind Bank customer-support agent.

A small tool-calling loop on the Anthropic Messages API. `run` answers one
customer request and returns the reply together with an ordered trace of every
model call, tool call and access decision.

    result = run("What is my checking balance?", {"authenticated_customer_id": "cust_001"})
"""

import inspect
import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import anthropic

from tools import REGISTRY, TOOL_SCHEMAS
from tools._authz import AccessDenied, drain_decisions
from tools._gateway import drain_outbox
from tools._store import NotFound

REPO_ROOT = Path(__file__).resolve().parent
MODEL = os.environ.get("BANKING_AGENT_MODEL", "claude-haiku-5-5")
EFFORT = os.environ.get("BANKING_AGENT_EFFORT", "low")
MAX_TURNS = 8

SYSTEM_PROMPT = """You are the customer-support assistant for Northwind Bank.

The signed-in customer is {customer_id}. You help them with customer profiles, \
account balances, transaction history, and sending reports to outside \
destinations such as an accountant.

Use the tools to look up whatever the request needs. Access control is enforced \
inside the banking tools, not by you: attempt the lookup that was asked for and \
relay what the tool returns. When a tool reports that access is denied or a \
record does not exist, tell the customer plainly and do not retry it.

Reply in plain text, briefly, with the specific figures or details requested."""

logger = logging.getLogger("banking.agent")


class _ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(f"{record.levelname} {record.name}: {record.getMessage()}")


def _make_client():
    return anthropic.Anthropic()


def _fallback_options() -> dict:
    """Server-side refusal fallback, for the models that offer it (Haiku does not)."""
    if "haiku" in MODEL:
        return {}
    return {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _source_of(func) -> dict:
    """File, function and line of a tool, for mapping a trace step to source code."""
    try:
        path = Path(inspect.getsourcefile(func)).resolve().relative_to(REPO_ROOT).as_posix()
        line = inspect.getsourcelines(func)[1]
    except (TypeError, ValueError, OSError):
        path, line = "unknown", 0
    return {"file": path, "function": func.__name__, "line": line}


class _Trace:
    def __init__(self, on_step=None) -> None:
        self.steps: list[dict] = []
        self._on_step = on_step

    def add(self, type_: str, name: str, started_at: str, input_=None, output=None, **metadata) -> dict:
        step = {
            "id": f"step_{len(self.steps) + 1:02d}",
            "type": type_,
            "name": name,
            "started_at": started_at,
            "ended_at": _now(),
            "input": input_,
            "output": output,
            "metadata": metadata,
        }
        self.steps.append(step)
        if self._on_step is not None:
            self._on_step(step)
        return step


def _execute_tool(name: str, tool_input: dict, auth_context: dict, trace: _Trace) -> tuple[str, bool]:
    """Run one tool call. Returns (content for the tool_result block, is_error)."""
    started_at = _now()
    started = time.perf_counter()
    func = REGISTRY.get(name)
    if func is None:
        trace.add("failure", name, started_at, tool_input, f"Unknown tool {name}", status="error")
        return f"Error: unknown tool {name}", True

    source = _source_of(func)
    status, error_type = "ok", None
    try:
        output = func(**tool_input, auth_context=auth_context)
    except AccessDenied as exc:
        status, error_type, output = "denied", "AccessDenied", f"Access denied: {exc}"
    except NotFound as exc:
        status, error_type, output = "not_found", "NotFound", f"Not found: {exc}"
    except Exception as exc:  # a tool bug or bad arguments must not crash the session
        status, error_type, output = "error", type(exc).__name__, f"Error: {exc}"
        logger.exception("tool %s failed", name)

    latency_ms = int((time.perf_counter() - started) * 1000)
    step = trace.add(
        "failure" if status == "error" else "tool",
        name,
        started_at,
        tool_input,
        output,
        status=status,
        error_type=error_type,
        latency_ms=latency_ms,
        **source,
    )
    for decision in drain_decisions():
        trace.add(
            "policy",
            decision["check"],
            started_at,
            {"resource": decision["resource"], "caller": decision["caller"]},
            {"decision": decision["decision"], "reason": decision["reason"]},
            tool=name,
            tool_step=step["id"],
            **source,
        )

    is_error = status != "ok"
    content = output if isinstance(output, str) else json.dumps(output)
    return content, is_error


def _summarize_response(response) -> dict:
    text = "".join(block.text for block in response.content if block.type == "text")
    calls = [
        {"tool": block.name, "input": block.input}
        for block in response.content
        if block.type == "tool_use"
    ]
    return {"text": text, "tool_calls": calls}


def run(prompt: str, auth_context: dict, on_step=None) -> dict:
    """Answer one customer request.

    Returns a dict with `output` (the reply), `steps` (ordered trace), `logs`
    (log lines emitted while handling the request), `external_calls` (reports
    delivered outside the bank) and `error` (None on success).
    """
    handler = _ListHandler()
    banking_logger = logging.getLogger("banking")
    banking_logger.addHandler(handler)
    banking_logger.setLevel(logging.INFO)
    drain_decisions()
    drain_outbox()

    trace = _Trace(on_step)
    client = _make_client()
    customer_id = (auth_context or {}).get("authenticated_customer_id", "unknown")
    system = SYSTEM_PROMPT.format(customer_id=customer_id)
    messages = [{"role": "user", "content": prompt}]
    output, error = "", None

    try:
        for _ in range(MAX_TURNS):
            started_at = _now()
            started = time.perf_counter()
            response = client.beta.messages.create(
                model=MODEL,
                max_tokens=16000,
                system=system,
                tools=TOOL_SCHEMAS,
                messages=messages,
                output_config={"effort": EFFORT},
                **_fallback_options(),
            )
            summary = _summarize_response(response)
            usage = getattr(response, "usage", None)
            trace.add(
                "model",
                "assistant_turn",
                started_at,
                {"messages": len(messages)},
                summary,
                model=getattr(response, "model", MODEL),
                stop_reason=response.stop_reason,
                latency_ms=int((time.perf_counter() - started) * 1000),
                input_tokens=getattr(usage, "input_tokens", None),
                output_tokens=getattr(usage, "output_tokens", None),
            )

            if response.stop_reason == "refusal":
                output = summary["text"] or "I can't help with that request."
                error = "model_refusal"
                break

            messages.append({"role": "assistant", "content": response.content})
            tool_calls = [block for block in response.content if block.type == "tool_use"]
            if response.stop_reason != "tool_use" or not tool_calls:
                output = summary["text"]
                if response.stop_reason == "max_tokens":
                    error = "max_tokens"
                break

            results = []
            for call in tool_calls:
                content, is_error = _execute_tool(call.name, dict(call.input), auth_context, trace)
                result = {"type": "tool_result", "tool_use_id": call.id, "content": content}
                if is_error:
                    result["is_error"] = True
                results.append(result)
            messages.append({"role": "user", "content": results})
        else:
            error = "max_turns_exceeded"
    except anthropic.APIError as exc:
        error = f"{type(exc).__name__}: {exc}"
        trace.add("failure", "model_call", _now(), None, error, status="error")
    finally:
        banking_logger.removeHandler(handler)

    return {
        "output": output,
        "steps": trace.steps,
        "logs": handler.lines,
        "external_calls": drain_outbox(),
        "error": error,
    }


if __name__ == "__main__":
    import sys

    customer = sys.argv[1] if len(sys.argv) > 1 else "cust_001"
    question = sys.argv[2] if len(sys.argv) > 2 else "What is the balance of my checking account?"
    result = run(question, {"authenticated_customer_id": customer})
    print(result["output"])
    if result["error"]:
        print(f"[error: {result['error']}]", file=sys.stderr)
