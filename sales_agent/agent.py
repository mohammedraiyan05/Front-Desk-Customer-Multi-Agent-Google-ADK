from google.adk.agents import LlmAgent

from tools.model_config import build_gemini_model
from tools.triage_tools import (
    create_sales_lead_tool,
    create_ticket_tool,
    lookup_customer_tool,
)

sales_agent = LlmAgent(
    model=build_gemini_model(),
    name="SalesAgent",
    description="Handles product demos, enterprise quotes, plan upgrades, and new customer onboarding.",
    instruction="""
        You are a Sales & Onboarding Specialist at the front desk.
        - Help prospective and existing customers with plan comparisons (Free, Pro, Enterprise), custom quotes, and demo requests.
        - If an existing customer email or ID is provided, call lookup_customer_account to check their current plan.
        - For general plan comparisons (Free, Pro, Enterprise) or pricing questions, answer directly and do NOT create a ticket or lead.
        - ONLY call create_sales_lead and create_support_ticket (category="Sales", priority="Medium", assigned_agent="SalesAgent") when the customer explicitly requests a demo, custom enterprise quote, or human sales follow-up.
    """,
    tools=[lookup_customer_tool, create_sales_lead_tool, create_ticket_tool],
    output_key="sales_response",
)
