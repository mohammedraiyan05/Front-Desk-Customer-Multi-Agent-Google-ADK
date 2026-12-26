import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "customer_agent")


def get_connection():
    """Return a MySQL connection to the customer_agent database with dictionary cursor."""
    return mysql.connector.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE,
    )


def init_database() -> None:
    """Create the customer_agent database, tables, and seed sample data in MySQL."""
    # Connect without database first to ensure customer_agent exists
    conn = mysql.connector.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
    )
    cur = conn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}`")
    cur.execute(f"USE `{MYSQL_DATABASE}`")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            customer_id VARCHAR(32) PRIMARY KEY,
            email VARCHAR(255) UNIQUE NOT NULL,
            name VARCHAR(255) NOT NULL,
            plan VARCHAR(50) NOT NULL,
            status VARCHAR(50) NOT NULL,
            mfa_enabled TINYINT(1) NOT NULL DEFAULT 1,
            open_tickets INT NOT NULL DEFAULT 0
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            order_id VARCHAR(32) PRIMARY KEY,
            customer_id VARCHAR(32) NOT NULL,
            item_name VARCHAR(255) NOT NULL,
            quantity INT NOT NULL,
            amount DECIMAL(10, 2) NOT NULL,
            delivery_status VARCHAR(50) NOT NULL,
            store_name VARCHAR(255) NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES accounts(customer_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tickets (
            ticket_id VARCHAR(32) PRIMARY KEY,
            customer_id VARCHAR(32) NOT NULL,
            order_id VARCHAR(32) NULL,
            assigned_agent VARCHAR(100) NOT NULL,
            category VARCHAR(100) NOT NULL,
            priority VARCHAR(50) NOT NULL,
            summary TEXT NOT NULL,
            status VARCHAR(50) NOT NULL DEFAULT 'Open',
            store_reply TEXT NULL,
            resolution VARCHAR(100) NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES accounts(customer_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS billing (
            billing_id VARCHAR(32) PRIMARY KEY,
            customer_id VARCHAR(32) NOT NULL,
            order_id VARCHAR(32) NULL,
            amount DECIMAL(10, 2) NOT NULL,
            payment_status VARCHAR(50) NOT NULL,
            cashback_status VARCHAR(50) DEFAULT 'None',
            notes TEXT NULL,
            FOREIGN KEY (customer_id) REFERENCES accounts(customer_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS sales (
            lead_id VARCHAR(32) PRIMARY KEY,
            customer_id VARCHAR(32) NULL,
            email VARCHAR(255) NOT NULL,
            requested_plan VARCHAR(50) NOT NULL,
            team_size INT NULL,
            quote_amount DECIMAL(10, 2) NULL,
            status VARCHAR(50) NOT NULL DEFAULT 'New'
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tech_support (
            incident_id VARCHAR(32) PRIMARY KEY,
            service_name VARCHAR(100) NOT NULL,
            status VARCHAR(50) NOT NULL,
            details TEXT NOT NULL
        )
        """
    )

    # Seed accounts if empty
    cur.execute("SELECT COUNT(*) FROM accounts")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO accounts (customer_id, email, name, plan, status, mfa_enabled, open_tickets) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            [
                ("CUST-1042", "alice@acme.com", "Alice Johnson", "Enterprise", "Active", 1, 1),
                ("CUST-2089", "bob@startup.io", "Bob Smith", "Pro", "Past Due", 1, 0),
                ("CUST-3055", "rahul@example.com", "Rahul Kumar", "Free", "Active", 0, 0),
            ],
        )

    # Seed orders if empty
    cur.execute("SELECT COUNT(*) FROM orders")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO orders (order_id, customer_id, item_name, quantity, amount, delivery_status, store_name) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            [
                ("ORD-1001", "CUST-3055", "Dairy Milk Chocolate", 2, 120.00, "Delivered", "FreshMart Store"),
                ("ORD-1002", "CUST-3055", "Lays Classic Chips", 1, 40.00, "Delivered", "FreshMart Store"),
                ("ORD-1003", "CUST-1042", "Wireless Mouse", 1, 850.00, "Delivered", "TechHub Store"),
            ],
        )

    # Seed tickets if empty
    cur.execute("SELECT COUNT(*) FROM tickets")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO tickets (ticket_id, customer_id, order_id, assigned_agent, category, priority, summary, status, store_reply, resolution) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            [
                (
                    "TKT-DEMO01",
                    "CUST-3055",
                    "ORD-1001",
                    "BillingAgent",
                    "Order/Delivery",
                    "High",
                    "Customer reported missing Dairy Milk Chocolate from ORD-1001.",
                    "Store Replied",
                    "Yes, we did not put that item in the delivery.",
                    None,
                )
            ],
        )

    # Seed billing if empty
    cur.execute("SELECT COUNT(*) FROM billing")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO billing (billing_id, customer_id, order_id, amount, payment_status, cashback_status, notes) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            [
                ("BIL-5001", "CUST-2089", None, 49.00, "Past Due", "None", "Card expired; customer updated card."),
                ("BIL-5002", "CUST-3055", "ORD-1001", 120.00, "Paid", "Eligible", "Paid via UPI"),
            ],
        )

    # Seed sales if empty
    cur.execute("SELECT COUNT(*) FROM sales")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO sales (lead_id, customer_id, email, requested_plan, team_size, quote_amount, status) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            [
                ("SAL-7001", "CUST-1042", "alice@acme.com", "Enterprise", 50, 1200.00, "Quoted"),
            ],
        )

    # Seed tech_support if empty
    cur.execute("SELECT COUNT(*) FROM tech_support")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO tech_support (incident_id, service_name, status, details) VALUES (%s, %s, %s, %s)",
            [
                ("INC-01", "API", "Operational", "All API endpoints healthy."),
                ("INC-02", "Web Dashboard", "Operational", "Normal latency."),
                ("INC-03", "Billing & Payments", "Operational", "Payment gateway operational."),
                ("INC-04", "SSO / Auth", "Degraded Performance", "Intermittent login timeouts reported."),
            ],
        )

    conn.commit()
    cur.close()
    conn.close()
