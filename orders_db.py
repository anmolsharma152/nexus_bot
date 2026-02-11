# MOCK DATABASE
# In a real app, this would be a SQL query or API call.

MOCK_ORDERS = {
    "ORD-101": {
        "item": "Gaming Laptop",
        "status": "Shipped",
        "location": "Berlin Hub",
        "notes": "Requires signature on delivery"
    },
    "ORD-102": {
        "item": "Mechanical Keyboard",
        "status": "Processing",
        "location": "Warehouse A",
        "notes": "Out of stock, restocking soon"
    },
    "ORD-103": {
        "item": "27-inch Monitor",
        "status": "Delivered",
        "location": "Front Porch",
        "notes": "Delivered at 2:00 PM"
    },
}

def lookup_order(order_id: str):
    """Fetch order details from the database."""
    # simple clean up to handle "ORD-101 " vs "ORD-101"
    clean_id = order_id.strip()
    return MOCK_ORDERS.get(clean_id)
