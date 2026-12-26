# Front-Desk Customer Triage Router (Google ADK)

A modular, production-hardened multi-agent customer triage and routing system built with the [Google Agent Development Kit (ADK)](https://google.github.io/adk-docs/), Gemini models, and a **MySQL (`customer_agent`)** database. It classifies incoming customer inquiries, delegates them to specialized front-desk agents, and validates the output in a `LoopAgent` quality gate with shared caching, checkpointing, and handoff tracing.

---

## Architecture & Workflow

```mermaid
flowchart TD
    U["Customer Inquiry"] --> L["TriageWithValidationLoop (LoopAgent, max_iterations=3)"]
    L --> R["FrontDeskTriageRouter (LlmAgent)<br/>Callbacks: before_agent_trace, after_agent_trace"]
    R --> B["BillingAgent (LlmAgent)<br/>Orders, Missing Items, Store Tickets, Billing & Cashback"]
    R --> T["TechnicalSupportAgent (LlmAgent)<br/>Service Status, Bugs & Troubleshooting"]
    R --> S["SalesAgent (LlmAgent)<br/>Plans, Quotes, Demos & Sales Leads"]
    R --> A["AccountAgent (LlmAgent)<br/>Profiles, MFA, Account Closure & GDPR"]
    L --> Q["TriageQualityGate (LlmAgent)<br/>Tool: validate_triage_output (escalates when valid)"]
```

---

## Key Features

- **MySQL Database (`customer_agent`) (`tools/database.py`):** Stores `accounts`, `orders`, `tickets`, `billing`, `sales`, and `tech_support` tables.
- **Missing-Item & Store-Ticket Workflow (`tools/triage_tools.py`, `billing_agent/agent.py`):**
  - Asks for Customer ID (or email) and Order ID if not provided.
  - Verifies whether the item was actually ordered (`check_order_item`).
  - If **not ordered**, informs the customer directly without creating a ticket.
  - If **ordered**, creates a store ticket (`create_support_ticket`) and tells the customer *"We will check with the store and let you know."*
  - Once the store replies (`check_store_ticket_reply`), offers **cashback** or a **free reorder without paying** (`resolve_missing_item_ticket`).
- **Smart Ticket Creation:** Agents answer directly whenever possible (billing status checks, known service incidents, plan comparisons, MFA/profile self-service steps) and **only** create tickets when human, store, or backend action is required.
- **Single Main Agent in ADK Web UI:** Only `triage_router` (`TriageWithValidationLoop`) is exposed as `root_agent` so `adk web` shows one unified front-desk agent.
- **Reliability & Guardrails:**
  - `LoopAgent` quality gate (`tools/guardrails.py`)
  - Shared 300s TTL cache (`tools/cache.py`)
  - JSON ticket checkpointing under `.adk/checkpoints/` (`tools/checkpoint.py`)
  - Handoff & duration tracing (`tools/tracing.py`)
  - Automatic Gemini API retries (`tools/model_config.py`)

---

## Setup & Running

1. **Activate your virtual environment and install dependencies** (Windows PowerShell):

   ```powershell
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Configure `.env`:**

   ```powershell
   Copy-Item .env.example .env
   ```

   Set `GOOGLE_API_KEY` and your MySQL credentials (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE=customer_agent`) in `.env`.

3. **Initialize the `customer_agent` MySQL database:**

   ```powershell
   python -c "from tools.database import init_database; init_database()"
   ```

4. **Run via ADK Web UI:**

   ```powershell
   adk web
   ```

   Open `http://127.0.0.1:8000` and select **`triage_router`**. (Use `+ Filter` -> `Final` in the Events tab to view only final responses.)

5. **Run via CLI:**

   ```powershell
   python .\main.py
   ```

---

## Sample Test Prompts

### Missing Item / Order Delivery (`BillingAgent`)
- **Ask without IDs (AI asks for Customer ID & Order ID):**
  > *"I ordered a Dairy Milk chocolate, but I did not receive it."*
- **Item WAS ordered (`ORD-1001` — creates store ticket):**
  > *"My Customer ID is CUST-3055 and Order ID is ORD-1001. I did not receive Dairy Milk Chocolate."*
- **Item was NOT ordered (`ORD-1002` — answers directly, no ticket):**
  > *"My Customer ID is CUST-3055 and Order ID is ORD-1002. I did not receive Dairy Milk Chocolate."*
- **Check store reply (`TKT-DEMO01` — offers cashback or free reorder):**
  > *"I'm CUST-3055. Can you check my ticket TKT-DEMO01 for order ORD-1001?"*

### Billing & Payments (`BillingAgent`)
- *"I'm bob@startup.io and my account shows Past Due, but I already updated my card. Can you check my billing status?"*
- *"I'm alice@acme.com and I was charged twice on my last invoice. Can I get a refund?"*

### Technical Support (`TechnicalSupportAgent`)
- *"Hi, I'm alice@acme.com. Our team is getting intermittent SSO login timeouts on the Web Dashboard this morning, and we need this looked at urgently."*

### Sales & Upgrades (`SalesAgent`)
- *"What is the difference between Pro and Enterprise plans?"*
- *"We're a 50-person team looking to upgrade from Pro to Enterprise. My email is bob@startup.io. Can we schedule a demo and get a custom quote?"*

### Account Management (`AccountAgent`)
- *"I'm alice@acme.com. How can I reset MFA for one of our team members who got a new phone?"*
- *"I'm CUST-3055 (rahul@example.com). I want to request a full GDPR data export of my account."*

---

## Screenshots

### 1. Order & Store Ticket Status Check (`BillingAgent`)
![Ticket Status Check](images/ticket_status_check.png)

### 2. Plan Comparison — Direct Answer Without Ticket (`SalesAgent`)
![Sales Plan Comparison](images/sales_plan_comparison.png)

### 3. Account MFA Reset (`AccountAgent`)
![Account MFA Reset](images/account_mfa_reset_ticket.png)
