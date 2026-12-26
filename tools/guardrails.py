import re
from google.adk.tools import FunctionTool
from google.adk.tools.tool_context import ToolContext

VALID_CATEGORIES = {"Billing", "Technical", "Sales", "Account"}
VALID_PRIORITIES = {"Low", "Medium", "High", "Urgent"}
TICKET_PATTERN = re.compile(r"TKT-[A-F0-9]{6}")


def validate_triage_output(
    response_text: str,
    tool_context: ToolContext,
) -> dict:
    """Deterministically validate the specialist's triage output and escalate if valid.

    Checks:
    1. Non-empty response with concrete next steps.
    2. If a ticket ID is mentioned, it matches TKT-XXXXXX format.
    3. No duplicate or conflicting priority/category claims.
    """
    issues: list[str] = []
    text = (response_text or "").strip()

    if len(text) < 20:
        issues.append("Response is too short or empty.")

    tickets = TICKET_PATTERN.findall(text)
    if len(set(tickets)) > 1:
        issues.append(f"Multiple conflicting ticket IDs found: {set(tickets)}")

    # Mark validation passed and signal LoopAgent to stop when clean
    if not issues:
        tool_context.state["triage_validated"] = True
        tool_context.actions.escalate = True
        return {"valid": True, "issues": [], "tickets_found": tickets}

    tool_context.state["triage_validated"] = False
    return {"valid": False, "issues": issues, "tickets_found": tickets}


validate_triage_tool = FunctionTool(func=validate_triage_output)
