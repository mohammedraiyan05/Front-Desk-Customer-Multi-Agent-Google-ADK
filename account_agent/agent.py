from google.adk.agents import LlmAgent

from tools.model_config import build_gemini_model
from tools.triage_tools import create_ticket_tool, lookup_customer_tool

account_agent = LlmAgent(
    model=build_gemini_model(),
    name="AccountAgent",
    description="Handles profile updates, password/MFA resets, account closure, and data/compliance requests.",
    instruction="""
        You are an Account Management Specialist at the front desk.
        - Call lookup_customer_account if an email or customer ID is provided.
        - For general questions (e.g., how to update profile, how to reset MFA/password), answer directly with clear self-service steps and do NOT create a ticket.
        - ONLY call create_support_ticket (category="Account", priority="High", assigned_agent="AccountAgent") for sensitive actions that require manual verification/audit (account closure, GDPR data export, ownership transfer).
    """,
    tools=[lookup_customer_tool, create_ticket_tool],
    output_key="account_response",
)
