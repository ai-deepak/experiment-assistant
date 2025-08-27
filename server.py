# server.py
import json
import re
from typing import Optional, Dict, Any, Tuple

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Agents SDK session
from agents import SQLiteSession, Runner

# --- Import your orchestrator constructs from openaisdk.py ---
# openaisdk.py must define these:
#   - orchestrator_agent (Agent)
#   - AppContext (dataclass)
#   - format_premium_line (function)  # if you followed my last version
from openaisdk import (
    orchestrator_agent,
    AppContext,
    format_premium_line,
    policy_details_agent,
    claim_status_agent,
    submit_claim_agent,
    calculate_premium_agent,
)  # type: ignore

# Direct REST fallback (to ensure UI even if the agent replies with plain text)
import api_client as rest_client

# If you don't have format_premium_line in openaisdk.py, implement a local fallback:
def _fallback_format_premium_line(payload: Dict[str, Any], inputs: Tuple[float, float] | None = None) -> Optional[str]:
    if not isinstance(payload, dict):
        return None
    cur_prem = payload.get("current_premium")
    new_prem = payload.get("new_premium")
    pol = payload.get("policy_id")
    cur_cov, new_cov = (inputs or (None, None))
    if any(x is None for x in [cur_prem, new_prem, pol]):
        return None
    cov_part = (
        f" for coverage increase from ${cur_cov:,.0f} to ${new_cov:,.0f}"
        if cur_cov is not None and new_cov is not None else ""
    )
    return f"Your premium would change from ${cur_prem:,.2f} to ${new_prem:,.2f}{cov_part} per period on policy {pol}."

try:
    _format_premium = format_premium_line  # from openaisdk
except Exception:
    _format_premium = _fallback_format_premium_line


# ---------------------------
# FastAPI app + CORS
# ---------------------------
app = FastAPI(title="Insurance Agents Server", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],    # tighten in prod
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

# ---------------------------
# Request / Response models
# ---------------------------
class ChatBody(BaseModel):
    text: str
    thread_id: Optional[str] = None

# in-memory session cache
_sessions: Dict[str, SQLiteSession] = {}

async def get_session(thread_id: str) -> SQLiteSession:
    sess = _sessions.get(thread_id)
    if not sess:
        # pass a filename as second arg to persist sessions on disk
        sess = SQLiteSession(thread_id)
        _sessions[thread_id] = sess
    return sess


# ---------------------------
# Utility: infer UI payloads
# ---------------------------
def _is_policy_payload(d: Dict[str, Any]) -> bool:
    # Heuristics: typical keys from your policy_details payload
    keys = set(d.keys())
    return bool({"plan", "deductible"}.intersection(keys)) or "collision_coverage" in keys

def _is_claim_payload(d: Dict[str, Any]) -> bool:
    keys = set(d.keys())
    return "claim_id" in keys or ("status" in keys and "policy_id" in keys)

def _shape_ui_from_tool_result(tool_name: str, output: Any) -> Optional[Dict[str, Any]]:
    """
    Build { type: 'policy_details'|'claim_status', data: ... } from tool outputs.
    Handles dict or list[dict].
    """
    if output is None:
        return None

    # Normalize to list for easier checks
    if isinstance(output, list):
        list_out = output
    else:
        list_out = [output]

    # Try to detect by tool name first
    if tool_name == "get_policy_details_tool":
        # expect single dict of fields for the policy
        obj = list_out[0] if list_out else {}
        if isinstance(obj, dict):
            return {"type": "policy_details", "data": obj}
    elif tool_name == "get_claim_status_tool":
        # could be single dict or list of claims
        if all(isinstance(x, dict) for x in list_out):
            # If there's only one, send object; else send list
            if len(list_out) == 1:
                return {"type": "claim_status", "data": list_out[0]}
            return {"type": "claim_status", "data": list_out}
    else:
        # fallback by shape if tool name is unknown
        if isinstance(output, dict) and _is_policy_payload(output):
            return {"type": "policy_details", "data": output}
        if isinstance(output, dict) and _is_claim_payload(output):
            return {"type": "claim_status", "data": output}
        if isinstance(output, list) and output and isinstance(output[0], dict) and _is_claim_payload(output[0]):
            return {"type": "claim_status", "data": output}

    return None


# ---------------------------
# POST /api/chat
# ---------------------------
@app.post("/api/chat")
async def chat(body: ChatBody) -> Dict[str, Any]:
    """
    Request:  { "text": "...", "thread_id": "web-123" }
    Response: {
      "reply": "assistant text",
      "expected_output": {...},   # for premium flow only
      "ui": { "type": "policy_details" | "claim_status", "data": {...} }  # optional
    }
    """
    thread_id = body.thread_id or "web-default"
    session = await get_session(thread_id)
    ctx = AppContext()

    # Run one turn through your orchestrator.
    result = await Runner.run(orchestrator_agent, body.text, session=session, context=ctx)

    # Default reply from the LLM
    reply_text: str = result.final_output

    # Inspect tool results to build UI hints and handle premium Expected Output + deterministic text
    tool_results = getattr(result, "tool_results", []) or []
    ui_block: Optional[Dict[str, Any]] = None
    expected_output: Optional[Dict[str, Any]] = None

    # If the orchestrator handed off but the specialist didn't run within the same turn,
    # run the specialist agent once to obtain concrete tool outputs we can shape into UI.
    target_agent = None
    for tr in tool_results:
        name = getattr(tr, "tool_name", "") or ""
        if name.startswith("transfer_to_"):
            target = name[len("transfer_to_"):]
            if target == getattr(policy_details_agent, "name", ""):
                target_agent = policy_details_agent
            elif target == getattr(claim_status_agent, "name", ""):
                target_agent = claim_status_agent
            elif target == getattr(submit_claim_agent, "name", ""):
                target_agent = submit_claim_agent
            elif target == getattr(calculate_premium_agent, "name", ""):
                target_agent = calculate_premium_agent
            break

    if target_agent is not None:
        followup = await Runner.run(target_agent, body.text, session=session, context=ctx)
        # Prefer follow-up outputs for UI shaping
        tool_results = getattr(followup, "tool_results", []) or tool_results
        # If the follow-up produced a clearer reply, use it
        try:
            if getattr(followup, "final_output", None):
                reply_text = followup.final_output  # type: ignore[attr-defined]
        except Exception:
            pass

    for tr in tool_results:
        name = getattr(tr, "tool_name", "") or ""
        output = getattr(tr, "output", None)

        # Build UI block for policy details and claim status
        ui_guess = _shape_ui_from_tool_result(name, output)
        if ui_guess and ui_block is None:
            ui_block = ui_guess

        # Premium special handling
        if name == "calculate_premium_tool" and isinstance(output, dict):
            # 1) the clean JSON you asked for
            expected_output = {
                "policy_id": output.get("policy_id"),
                "current_premium": output.get("current_premium"),
                "new_premium": output.get("new_premium"),
            }
            # 2) build deterministic sentence (uses inputs if tool attached them)
            inputs = output.get("_inputs") if isinstance(output, dict) else None
            cov_tuple = None
            if isinstance(inputs, dict):
                cov_tuple = (inputs.get("current_coverage"), inputs.get("new_coverage"))
            line = _format_premium(output, cov_tuple)
            if line:
                reply_text = line  # override generic LLM text with deterministic sentence

    response: Dict[str, Any] = {"reply": reply_text}
    # Fallback: if no UI yet, try to infer from the user's text and call REST directly
    if ui_block is None:
        txt = body.text or ""
        user_id_match = re.search(r"\bUSER-\d+\b", txt, flags=re.IGNORECASE)
        claim_id_match = re.search(r"\b\d{5,}\b", txt)
        try:
            if user_id_match:
                data = rest_client.get_policy_details(user_id_match.group(0))
                if isinstance(data, dict) and data:
                    ui_block = {"type": "policy_details", "data": data}
            elif claim_id_match and ("claim" in txt.lower()):
                data = rest_client.get_claim_status(claim_id_match.group(0))
                if isinstance(data, dict) and data:
                    ui_block = {"type": "claim_status", "data": data}
        except Exception:
            pass
    if expected_output is not None:
        response["expected_output"] = expected_output
    if ui_block is not None:
        response["ui"] = ui_block
    return response
