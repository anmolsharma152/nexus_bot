"""CommerceCortex — SQL-backed tools for e-commerce operations."""
import re
from contextlib import contextmanager
from langchain_core.tools import tool
from psycopg.rows import dict_row

from config import logger

_pool = None


def set_pool(pool):
    global _pool
    _pool = pool


@contextmanager
def _get_conn():
    if not _pool:
        raise RuntimeError("Database pool not initialized. Call set_pool() first.")
    with _pool.connection() as conn:
        yield conn


def _validate_order_id(order_id: str) -> str:
    order_id = order_id.strip().upper()
    if not re.match(r"^ORD-\d+$", order_id):
        raise ValueError("Invalid order ID format. Expected format: ORD-XXX (e.g., ORD-101).")
    return order_id


def _validate_customer_id(customer_id: str) -> str:
    customer_id = customer_id.strip().upper()
    if not re.match(r"^CUST-\d+$", customer_id):
        raise ValueError("Invalid customer ID format. Expected format: CUST-XXX (e.g., CUST-001).")
    return customer_id


@tool
def check_order_status(order_id: str) -> str:
    """Look up the current status, location, and notes for an order by its ID (e.g., ORD-101)."""
    try:
        order_id = _validate_order_id(order_id)
    except ValueError as e:
        return str(e)

    logger.debug(f"Querying order status for {order_id}")
    with _get_conn() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "SELECT order_id, customer_id, item, status, location, notes FROM orders WHERE order_id = %s",
                (order_id,)
            )
            row = cur.fetchone()
            if row:
                return (
                    f"Order {row['order_id']} ({row['item']})\n"
                    f"  Customer: {row['customer_id']}\n"
                    f"  Status:   {row['status']}\n"
                    f"  Location: {row['location'] or 'N/A'}\n"
                    f"  Notes:    {row['notes'] or 'None'}"
                )
            return f"Order {order_id} not found in the database."


@tool
def list_customer_orders(customer_id: str) -> str:
    """List all orders for a customer by their customer ID (e.g., CUST-001)."""
    try:
        customer_id = _validate_customer_id(customer_id)
    except ValueError as e:
        return str(e)

    logger.debug(f"Listing orders for {customer_id}")
    with _get_conn() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "SELECT order_id, item, status, location FROM orders WHERE customer_id = %s ORDER BY created_at DESC",
                (customer_id,)
            )
            rows = cur.fetchall()
            if rows:
                lines = [f"Orders for {customer_id} ({len(rows)} total):"]
                for r in rows:
                    lines.append(f"  • {r['order_id']}: {r['item']} — {r['status']} ({r['location'] or 'N/A'})")
                return "\n".join(lines)
            return f"No orders found for customer {customer_id}."


@tool
def check_return_status(order_id: str) -> str:
    """Check if a return has been filed for an order and its current status."""
    try:
        order_id = _validate_order_id(order_id)
    except ValueError as e:
        return str(e)

    logger.debug(f"Checking return status for {order_id}")
    with _get_conn() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """SELECT r.return_id, r.reason, r.status, r.escalated, r.notes
                   FROM returns r
                   WHERE r.order_id = %s""",
                (order_id,)
            )
            row = cur.fetchone()
            if row:
                escalation = "⚠️ ESCALATED" if row['escalated'] else "No"
                return (
                    f"Return {row['return_id']} for order {order_id}\n"
                    f"  Reason:    {row['reason']}\n"
                    f"  Status:    {row['status']}\n"
                    f"  Escalated: {escalation}\n"
                    f"  Notes:     {row['notes'] or 'None'}"
                )
            return f"No return has been filed for order {order_id}."


@tool
def initiate_return(order_id: str, reason: str) -> str:
    """File a return request for an order. This will be reviewed by a human operator before approval. Provide the order ID and reason for return."""
    try:
        order_id = _validate_order_id(order_id)
    except ValueError as e:
        return str(e)

    logger.debug(f"Initiating return for {order_id}: {reason}")
    with _get_conn() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            # Verify order exists and is delivered
            cur.execute("SELECT status, item FROM orders WHERE order_id = %s", (order_id,))
            order = cur.fetchone()
            if not order:
                return f"Order {order_id} not found."
            if order['status'] != 'Delivered':
                return f"Cannot initiate return — order {order_id} status is '{order['status']}'. Only delivered orders are eligible."

            # Check for existing return
            cur.execute("SELECT return_id FROM returns WHERE order_id = %s", (order_id,))
            existing = cur.fetchone()
            if existing:
                return f"A return ({existing['return_id']}) already exists for order {order_id}."

            # Generate next return ID
            cur.execute("SELECT COUNT(*) AS cnt FROM returns")
            count = cur.fetchone()['cnt']
            new_return_id = f"RET-{count + 1:03d}"

            cur.execute(
                "INSERT INTO returns (return_id, order_id, reason, status) VALUES (%s, %s, %s, %s)",
                (new_return_id, order_id, reason, 'Pending')
            )
            conn.commit()
            return (
                f"✅ Return {new_return_id} initiated for {order['item']} (order {order_id}).\n"
                f"  Reason: {reason}\n"
                f"  Status: Pending human approval."
            )


@tool
def check_stock(item_name: str) -> str:
    """Check inventory stock levels for an item. Use the product name (e.g., 'Gaming Laptop')."""
    logger.debug(f"Checking stock for '{item_name}'")
    with _get_conn() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "SELECT item_name, sku, stock_qty, warehouse, restock_eta FROM inventory WHERE item_name ILIKE %s",
                (f"%{item_name}%",)
            )
            rows = cur.fetchall()
            if rows:
                lines = []
                for r in rows:
                    status = f"{r['stock_qty']} in stock" if r['stock_qty'] > 0 else "OUT OF STOCK"
                    restock = f" (Restock ETA: {r['restock_eta']})" if r['restock_eta'] else ""
                    lines.append(
                        f"{r['item_name']} [{r['sku']}]\n"
                        f"  Stock:     {status}{restock}\n"
                        f"  Warehouse: {r['warehouse'] or 'Unknown'}"
                    )
                return "\n".join(lines)
            return f"No inventory records found matching '{item_name}'."
