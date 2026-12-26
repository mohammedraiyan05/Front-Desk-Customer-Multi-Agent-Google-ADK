import uuid
from google.adk.tools import FunctionTool

from tools.cache import shared_cache
from tools.checkpoint import load_checkpoint, save_checkpoint
from tools.database import get_connection


def lookup_customer_account(email_or_id: str) -> dict:
    """Look up a customer's account tier, status, MFA, and open tickets from MySQL customer_agent."""
    key = email_or_id.strip().lower()
    cached = shared_cache.get(f"customer:{key}")
    if cached is not None:
        return {**cached, "cache_hit": True}

    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT * FROM accounts WHERE LOWER(email) = %s OR LOWER(customer_id) = %s",
        (key, key),
    )
    row = cur.fetchone()
    cur.close()
    conn.close()

    if row:
        result = {"found": True, **row}
        shared_cache.set(f"customer:{key}", result)
        return result

    return {
        "found": False,
        "customer_id": "CUST-GUEST",
        "name": "Guest Customer",
        "plan": "Free",
        "status": "Active",
        "note": f"No account found for '{email_or_id}'.",
    }


def check_order_item(order_id: str, item_name: str) -> dict:
    """Check whether a specific item was ordered in the given order_id."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT * FROM orders WHERE LOWER(order_id) = %s",
        (order_id.strip().lower(),),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()

    if not rows:
        return {
            "order_found": False,
            "item_ordered": False,
            "message": f"Order '{order_id}' was not found in our records.",
        }

    target = item_name.strip().lower()
    for row in rows:
        if target in row["item_name"].lower():
            row["amount"] = float(row["amount"])
            return {
                "order_found": True,
                "item_ordered": True,
                "order": row,
                "message": f"Confirmed: '{row['item_name']}' was ordered in {row['order_id']} from {row['store_name']}.",
            }

    ordered_items = [r["item_name"] for r in rows]
    return {
        "order_found": True,
        "item_ordered": False,
        "ordered_items": ordered_items,
        "message": f"Sorry, you did not order '{item_name}' while placing order {order_id}. Items in this order: {', '.join(ordered_items)}.",
    }


def create_support_ticket(
    customer_id: str,
    category: str,
    priority: str,
    summary: str,
    order_id: str = "",
    assigned_agent: str = "FrontDesk",
) -> dict:
    """Create a support or store ticket in MySQL customer_agent and return its ticket ID."""
    checkpoint_key = f"ticket:{customer_id}:{category}:{order_id}"
    existing = load_checkpoint(customer_id, checkpoint_key)
    if existing is not None:
        return {**existing, "resumed_from_checkpoint": True}

    ticket_id = f"TKT-{uuid.uuid4().hex[:6].upper()}"
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO tickets (ticket_id, customer_id, order_id, assigned_agent, category, priority, summary, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, 'Open')
        """,
        (ticket_id, customer_id, order_id or None, assigned_agent, category, priority, summary),
    )
    conn.commit()
    cur.close()
    conn.close()

    result = {
        "status": "Open",
        "ticket_id": ticket_id,
        "customer_id": customer_id,
        "order_id": order_id or None,
        "assigned_agent": assigned_agent,
        "category": category,
        "priority": priority,
        "summary": summary,
    }
    save_checkpoint(customer_id, checkpoint_key, result)
    return result


def check_store_ticket_reply(ticket_id: str) -> dict:
    """Check if the store has replied to a missing-item ticket."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT * FROM tickets WHERE LOWER(ticket_id) = %s",
        (ticket_id.strip().lower(),),
    )
    row = cur.fetchone()
    cur.close()
    conn.close()

    if not row:
        return {"found": False, "message": f"Ticket '{ticket_id}' not found."}

    return {
        "found": True,
        "ticket_id": row["ticket_id"],
        "status": row["status"],
        "store_reply": row["store_reply"],
        "resolution": row["resolution"],
        "order_id": row["order_id"],
    }


def resolve_missing_item_ticket(ticket_id: str, resolution_choice: str) -> dict:
    """Record the customer's chosen resolution ('Cashback' or 'Free Reorder') for a store-confirmed missing item."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT * FROM tickets WHERE LOWER(ticket_id) = %s",
        (ticket_id.strip().lower(),),
    )
    row = cur.fetchone()
    if not row:
        cur.close()
        conn.close()
        return {"updated": False, "message": f"Ticket '{ticket_id}' not found."}

    cur.execute(
        "UPDATE tickets SET status = 'Resolved', resolution = %s WHERE ticket_id = %s",
        (resolution_choice, row["ticket_id"]),
    )
    if row["order_id"] and "cashback" in resolution_choice.lower():
        cur.execute(
            "UPDATE billing SET cashback_status = 'Issued' WHERE order_id = %s",
            (row["order_id"],),
        )
    conn.commit()
    cur.close()
    conn.close()
    return {
        "updated": True,
        "ticket_id": row["ticket_id"],
        "resolution": resolution_choice,
        "status": "Resolved",
    }


def check_billing_status(customer_id: str) -> dict:
    """Check billing and cashback records for a customer from MySQL customer_agent."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT * FROM billing WHERE LOWER(customer_id) = %s",
        (customer_id.strip().lower(),),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    for r in rows:
        r["amount"] = float(r["amount"])
    return {"records": rows}


def create_sales_lead(
    email: str,
    requested_plan: str,
    team_size: int = 1,
    customer_id: str = "",
) -> dict:
    """Create a new sales lead/quote request in MySQL customer_agent."""
    lead_id = f"SAL-{uuid.uuid4().hex[:4].upper()}"
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO sales (lead_id, customer_id, email, requested_plan, team_size, status)
        VALUES (%s, %s, %s, %s, %s, 'New')
        """,
        (lead_id, customer_id or None, email, requested_plan, team_size),
    )
    conn.commit()
    cur.close()
    conn.close()
    return {
        "lead_id": lead_id,
        "email": email,
        "requested_plan": requested_plan,
        "team_size": team_size,
        "status": "New",
    }


def check_service_status() -> dict:
    """Check the current operational status of core platform services from MySQL customer_agent."""
    cached = shared_cache.get("service_status")
    if cached is not None:
        return {**cached, "cache_hit": True}

    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT service_name, status, details FROM tech_support")
    rows = cur.fetchall()
    cur.close()
    conn.close()

    services = {r["service_name"]: f"{r['status']} ({r['details']})" for r in rows}
    overall = "Degraded" if any(r["status"] != "Operational" for r in rows) else "Operational"
    result = {"overall": overall, "services": services}
    shared_cache.set("service_status", result)
    return result


lookup_customer_tool = FunctionTool(func=lookup_customer_account)
check_order_item_tool = FunctionTool(func=check_order_item)
create_ticket_tool = FunctionTool(func=create_support_ticket)
check_store_reply_tool = FunctionTool(func=check_store_ticket_reply)
resolve_missing_item_tool = FunctionTool(func=resolve_missing_item_ticket)
check_billing_tool = FunctionTool(func=check_billing_status)
create_sales_lead_tool = FunctionTool(func=create_sales_lead)
service_status_tool = FunctionTool(func=check_service_status)
