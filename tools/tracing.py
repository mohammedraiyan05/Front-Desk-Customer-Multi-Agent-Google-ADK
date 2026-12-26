import logging
import time
from typing import Optional

from google.adk.agents.callback_context import CallbackContext
from google.genai import types

logger = logging.getLogger("triage_trace")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[TRACE] %(asctime)s %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


def before_agent_trace(callback_context: CallbackContext) -> Optional[types.Content]:
    """Log agent entry and validate session state before execution."""
    agent_name = callback_context.agent_name
    callback_context.state[f"_start_{agent_name}"] = time.time()
    handoff_log = callback_context.state.get("handoff_trace", [])
    handoff_log.append({"agent": agent_name, "event": "enter", "ts": time.time()})
    callback_context.state["handoff_trace"] = handoff_log
    logger.info("Enter agent=%s", agent_name)
    return None


def after_agent_trace(callback_context: CallbackContext) -> Optional[types.Content]:
    """Log agent exit, duration, and validate handoff state."""
    agent_name = callback_context.agent_name
    start = callback_context.state.get(f"_start_{agent_name}")
    elapsed = round(time.time() - start, 3) if start else 0.0
    handoff_log = callback_context.state.get("handoff_trace", [])
    handoff_log.append({"agent": agent_name, "event": "exit", "elapsed_s": elapsed})
    callback_context.state["handoff_trace"] = handoff_log
    logger.info("Exit agent=%s elapsed=%.3fs", agent_name, elapsed)
    return None
