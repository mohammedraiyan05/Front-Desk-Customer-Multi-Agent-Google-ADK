from google.adk.agents import LlmAgent

from tools.model_config import build_gemini_model
from tools.triage_tools import create_ticket_tool, lookup_customer_tool, service_status_tool

technical_support_agent = LlmAgent(
    model=build_gemini_model(),
    name="TechnicalSupportAgent",
    description="Handles bugs, outages, API errors, SSO/login issues, and technical troubleshooting.",
    instruction="""
        You are a Technical Support Specialist at the front desk.
        - Always call check_service_status when a customer reports an outage, login/SSO issue, or API error to see if there is a known incident in customer_agent.db.
        - If a customer email or ID is provided, call lookup_customer_account to verify their plan tier.
        - If the issue is a known incident (from check_service_status) or can be answered with troubleshooting steps, answer directly and do NOT create a ticket.
        - ONLY call create_support_ticket (category="Technical", assigned_agent="TechnicalSupportAgent", priority="Urgent"/"High"/"Medium") if the issue is unresolved after troubleshooting or requires engineering investigation.
    """,
    tools=[service_status_tool, lookup_customer_tool, create_ticket_tool],
    output_key="technical_support_response",
)
