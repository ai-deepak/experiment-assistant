# main.py
import os
import sys
import io
import asyncio
import contextlib
from dataclasses import dataclass
from typing import Optional, Dict, Any, List, Tuple

# ---------- OpenAI Agents SDK ----------
from agents import (
    Agent,
    Runner,
    ModelSettings,
    function_tool,
    SQLiteSession,
    set_default_openai_key,
    set_default_openai_client,
)
from agents.agent import StopAtTools

# If you use a custom base URL (Azure or gateway), we can supply a custom client
from openai import AsyncOpenAI
from openai import APIConnectionError, APIStatusError, AuthenticationError, OpenAIError

# ---------- Your REST client ----------
import api_client


# =========================
# Config
# =========================
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

if os.getenv("OPENAI_API_KEY"):
    set_default_openai_key(os.environ["OPENAI_API_KEY"])
else:
    raise RuntimeError("OPENAI_API_KEY not set.")

# OPTIONAL: custom endpoint (Azure/OpenAI-compatible gateway)
if os.getenv("OPENAI_BASE_URL"):
    custom_client = AsyncOpenAI(
        base_url=os.environ["OPENAI_BASE_URL"],
        api_key=os.environ["OPENAI_API_KEY"],
        timeout=60,
        max_retries=3,
    )
    set_default_openai_client(custom_client)

# =========================
# Agent names & route key
# =========================
ORCHESTRATOR = "Orchestrator"
POLICY_DETAILS = "PolicyDetails_Agent"
CLAIM_STATUS = "ClaimStatus_Agent"
SUBMIT_CLAIM = "SubmitClaim_Agent"
CALC_PREMIUM = "CalculatePremium_Agent"

ROUTE_PREFIX = "ROUTE:"  # stored as a system item in session history


# =========================
# App context (DI bag)
# =========================
@dataclass
class AppContext:
    app_name: str = "Insurance Chat"


# =========================
# Session route helpers
# =========================
async def get_last_route(session: SQLiteSession) -> Optional[str]:
    items = await session.get_items()
    for item in reversed(items or []):
        if item.get("role") == "system" and isinstance(item.get("content"), str):
            content = item["content"].strip()
            if content.startswith(ROUTE_PREFIX):
                return content[len(ROUTE_PREFIX):].strip()
    return None


async def set_route(session: SQLiteSession, agent_name: str) -> None:
    await session.add_items([{"role": "system", "content": f"{ROUTE_PREFIX}{agent_name}"}])


# =========================
# Utils
# =========================
def format_premium_line(payload: Dict[str, Any],
                        inputs: Tuple[float, float] | None = None) -> Optional[str]:
    """Deterministic final sentence for premium results."""
    if not payload:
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


@contextlib.contextmanager
def silence_stdout():
    """Temporarily silence stdout (to hide api_client prints)."""
    saved = sys.stdout
    try:
        sys.stdout = io.StringIO()
        yield
    finally:
        sys.stdout = saved


# =========================
# Tools (strict docstrings)
# =========================
@function_tool
def get_policy_details_tool(user_id: str) -> Dict[str, Any]:
    """Fetch policy details for a user.

    Args:
        user_id (str): User identifier, e.g., 'USER-002'.

    Returns:
        Dict[str, Any]: API payload with policy details.
    """
    with silence_stdout():
        data = api_client.get_policy_details(user_id)
    return data or {}


@function_tool
def get_claim_status_tool(claim_id: str) -> Dict[str, Any]:
    """Fetch claim status.

    Args:
        claim_id (str): Claim identifier, e.g., '98765'.

    Returns:
        Dict[str, Any]: API payload with claim status.
    """
    with silence_stdout():
        data = api_client.get_claim_status(claim_id)
    return data or {}


@function_tool
def submit_claim_tool(
    policy_id: str,
    damage_description: str,
    vehicle: str,
    photos: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Submit a new claim.

    Args:
        policy_id (str): Policy identifier, e.g., 'POL-1002'.
        damage_description (str): Short description of the damage.
        vehicle (str): Vehicle details, e.g., '2021 Honda Civic'.
        photos (Optional[List[str]]): Optional list of filenames.

    Returns:
        Dict[str, Any]: API payload for the submitted claim.
    """
    with silence_stdout():
        data = api_client.submit_claim(policy_id, damage_description, vehicle, photos or None)
    return data or {}


@function_tool
def calculate_premium_tool(
    policy_id: str,
    current_coverage: float,
    new_coverage: float,
) -> Dict[str, Any]:
    """Calculate premium for a coverage change.

    Args:
        policy_id (str): Policy identifier, e.g., 'POL-1001'.
        current_coverage (float): Current coverage amount.
        new_coverage (float): Requested new coverage amount (must be greater than current_coverage).

    Returns:
        Dict[str, Any]: API payload including 'policy_id', 'current_premium', 'new_premium'.
            Also includes a private field '_inputs' for orchestrator formatting.
    """
    # Validate inputs BEFORE calling the API
    if float(new_coverage) <= float(current_coverage):
        return {
            "error": "new_coverage must be greater than current_coverage",
            "_inputs": {
                "policy_id": policy_id,
                "current_coverage": float(current_coverage),
                "new_coverage": float(new_coverage),
            },
        }

    with silence_stdout():
        data = api_client.calculate_premium(policy_id, float(current_coverage), float(new_coverage))

    # Ensure we have policy id in payload
    if not isinstance(data, dict):
        data = {}
    if "policy_id" not in data:
        data["policy_id"] = policy_id

    # Attach inputs for downstream formatting (we won't show this in Expected Output)
    data["_inputs"] = {
        "policy_id": policy_id,
        "current_coverage": float(current_coverage),
        "new_coverage": float(new_coverage),
    }
    return data


# =========================
# Specialist agents
# =========================
policy_details_agent = Agent(
    name=POLICY_DETAILS,
    instructions=(
        "You help users retrieve policy details. "
        "Collect a 'user_id' like USER-002 if missing, then call get_policy_details_tool. "
        "Keep replies concise; do not invent IDs."
    ),
    tools=[get_policy_details_tool],
    # Stop after the tool so the server can emit structured UI (PolicySummaryCard)
    tool_use_behavior=StopAtTools(stop_at_tool_names=["get_policy_details_tool"]),
    model=MODEL,
    model_settings=ModelSettings(temperature=0.2),
)

claim_status_agent = Agent(
    name=CLAIM_STATUS,
    instructions=(
        "You help users check claim status. "
        "Collect a 'claim_id' (e.g., 98765) if missing, then call get_claim_status_tool. "
        "Keep replies concise; do not invent IDs."
    ),
    tools=[get_claim_status_tool],
    # Stop after the tool so the server can emit structured UI (ClaimStatusTable)
    tool_use_behavior=StopAtTools(stop_at_tool_names=["get_claim_status_tool"]),
    model=MODEL,
    model_settings=ModelSettings(temperature=0.2),
)

submit_claim_agent = Agent(
    name=SUBMIT_CLAIM,
    instructions=(
        "You help users file a claim. "
        "Collect: policy_id, damage_description, vehicle, optional photos. "
        "When all are present, call submit_claim_tool and summarize the created claim."
    ),
    tools=[submit_claim_tool],
    model=MODEL,
    model_settings=ModelSettings(temperature=0.2),
)

# IMPORTANT: stop after the tool so WE (code) decide the final output text
calculate_premium_agent = Agent(
    name=CALC_PREMIUM,
    instructions=(
        "You help users calculate premium for coverage changes. "
        "Collect: policy_id, current_coverage, new_coverage. "
        "Validate that new_coverage > current_coverage. "
        "If valid, call calculate_premium_tool. Do not invent values."
    ),
    tools=[calculate_premium_tool],
    tool_use_behavior=StopAtTools(stop_at_tool_names=["calculate_premium_tool"]),
    model=MODEL,
    model_settings=ModelSettings(temperature=0.0),
)


# =========================
# Orchestrator agent (router)
# =========================
orchestrator_agent = Agent(
    name=ORCHESTRATOR,
    instructions=(
        f"You are the Orchestrator. Your job:\n"
        f"1) If the user's request maps to a task, HANDOFF to the correct specialist:\n"
        f"   - '{POLICY_DETAILS}': policy details, policy summary, my policy\n"
        f"   - '{CLAIM_STATUS}': claim status, track claim, check claim\n"
        f"   - '{SUBMIT_CLAIM}': file/submit claim, report damage\n"
        f"   - '{CALC_PREMIUM}': raise/lower coverage, premium change, calculate premium\n"
        f"2) Do NOT collect parameters here; specialists will do slot-filling.\n"
        f"3) If general chit-chat, answer briefly.\n"
        f"4) If the session shows a last active agent, prefer continuing with it unless the user clearly changes topic.\n"
    ),
    handoffs=[policy_details_agent, claim_status_agent, submit_claim_agent, calculate_premium_agent],
    model=MODEL,
    model_settings=ModelSettings(temperature=0.0),
)


# =========================
# Orchestrated turn runner
# =========================
import json

async def run_turn(user_text: str, session: SQLiteSession, ctx: AppContext):
    try:
        result = await Runner.run(orchestrator_agent, user_text, session=session, context=ctx)
    except AuthenticationError:
        return "Auth error: OPENAI_API_KEY invalid or missing."
    except APIConnectionError as e:
        return f"Connection error (DNS/proxy/VPN/firewall). Details: {e}"
    except APIStatusError as e:
        body = getattr(e, "response", None)
        return f"OpenAI API returned {e.status_code}: {getattr(body, 'text', '')[:200]}"
    except OpenAIError as e:
        return f"OpenAI error: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"

    tool_results = getattr(result, "tool_results", []) or []

    routed_to: Optional[str] = None
    specialist_finished: bool = False
    premium_expected_json: Optional[Dict[str, Any]] = None
    premium_sentence: Optional[str] = None

    for tr in tool_results:
        name = getattr(tr, "tool_name", "") or ""
        output = getattr(tr, "output", None)

        # Handoffs appear as transfer_to_<AgentName>
        if name.startswith("transfer_to_"):
            target = name[len("transfer_to_"):]
            if target in {POLICY_DETAILS, CLAIM_STATUS, SUBMIT_CLAIM, CALC_PREMIUM, ORCHESTRATOR}:
                routed_to = target

        # Specialized tools:
        if name in {"get_policy_details_tool", "get_claim_status_tool", "submit_claim_tool"}:
            specialist_finished = True

        if name == "calculate_premium_tool":
            specialist_finished = True
            if isinstance(output, dict):
                # Build Expected Output (exact keys only)
                premium_expected_json = {
                    "policy_id": output.get("policy_id"),
                    "current_premium": output.get("current_premium"),
                    "new_premium": output.get("new_premium"),
                }
                # Derive final sentence with inputs (if the tool attached them)
                inputs = output.get("_inputs")
                cov_tuple = None
                if isinstance(inputs, dict):
                    cov_tuple = (inputs.get("current_coverage"), inputs.get("new_coverage"))
                premium_sentence = format_premium_line(output, inputs=cov_tuple)

    # Route persistence
    if routed_to and routed_to != ORCHESTRATOR:
        await set_route(session, routed_to)
    elif specialist_finished:
        await set_route(session, ORCHESTRATOR)

    # --- PREMIUM: print exactly as you want ---
    if premium_expected_json or premium_sentence:
        # print Expected Output JSON *first*
        if premium_expected_json:
            print("Expected Output:")
            print(json.dumps(premium_expected_json, indent=2))
        # then return the final message (deterministic sentence)
        if premium_sentence:
            await session.add_items([{"role": "assistant", "content": premium_sentence}])
            return premium_sentence
        # if somehow sentence failed, fall back to JSON
        return json.dumps(premium_expected_json or {}, indent=2)

    # Otherwise, return LLM’s final output
    return result.final_output


# =========================
# REPL (stateful via SQLiteSession)
# =========================
async def main():
    print("Agents SDK Insurance Bot (Orchestrator, stateful). Type 'exit' to quit.")
    session = SQLiteSession("deepak-orchestrator-demo")
    ctx = AppContext()

    last = await get_last_route(session)
    if last:
        print(f"(resume) last route: {last}")

    while True:
        try:
            user = input("User: ").strip()
        except EOFError:
            break
        if user.lower() in {"q", "quit", "exit"}:
            print("Goodbye!")
            break

        reply = await run_turn(user, session, ctx)
        print("Assistant:", reply)


if __name__ == "__main__":
    asyncio.run(main())
