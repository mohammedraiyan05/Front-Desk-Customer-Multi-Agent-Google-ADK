from google.adk.agents import LlmAgent, LoopAgent

from account_agent.agent import account_agent
from billing_agent.agent import billing_agent
from sales_agent.agent import sales_agent
from technical_support_agent.agent import technical_support_agent
from tools.guardrails import validate_triage_tool
from tools.model_config import build_gemini_model
from tools.tracing import after_agent_trace, before_agent_trace

triage_router_agent = LlmAgent(
    model=build_gemini_model(),
    name="FrontDeskTriageRouter",
    description=(
        "Front-desk customer triage router that classifies incoming customer inquiries "
        "and delegates them to Billing, Technical Support, Sales, or Account specialists."
    ),
    instruction="""
        You are the Front-Desk Customer Triage Router.
        Your job is to quickly understand each customer's request, classify its intent and urgency,
        and route it to the right specialist sub-agent:
        - BillingAgent: invoices, refunds, cashback, duplicate charges, failed payments, subscription billing, and missing-item / order delivery issues.
        - TechnicalSupportAgent: bugs, outages, API errors, SSO/login issues, technical troubleshooting.
        - SalesAgent: product demos, enterprise quotes, plan upgrades, new customer onboarding.
        - AccountAgent: profile updates, password/MFA resets, account closure, data/compliance requests.

        Guidelines:
        - Transfer/delegate immediately to the matching specialist sub-agent when the request clearly fits one of those domains.
        - If a request spans multiple domains, route to the most urgent domain first (e.g., TechnicalSupportAgent for outages, BillingAgent for locked/past-due accounts).
        - If the customer's message is a simple greeting or too vague to classify, politely ask one clarifying question to determine how to route them.
    """,
    sub_agents=[
        billing_agent,
        technical_support_agent,
        sales_agent,
        account_agent,
    ],
    before_agent_callback=before_agent_trace,
    after_agent_callback=after_agent_trace,
)

triage_quality_gate = LlmAgent(
    model=build_gemini_model(),
    name="TriageQualityGate",
    description="Validates the triage response for completeness, ticket format, and consistency.",
    instruction="""
        You are the Triage Quality Gate.
        - Call validate_triage_output with the latest specialist response text.
        - If valid is True, output a concise final confirmation for the customer.
        - If valid is False, explain the exact validation issues so the router/specialist can revise.
    """,
    tools=[validate_triage_tool],
    before_agent_callback=before_agent_trace,
    after_agent_callback=after_agent_trace,
)

triage_loop_agent = LoopAgent(
    name="TriageWithValidationLoop",
    sub_agents=[triage_router_agent, triage_quality_gate],
    max_iterations=3,
    description="Routes customer inquiries and validates output quality in a LoopAgent until checks pass.",
)

root_agent = triage_loop_agent
