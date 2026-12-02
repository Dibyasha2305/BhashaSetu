
# BhashaSetu
# Mock Tools for Customer Support Benchmark

ORDERS = {
    "ORD101": {
        "status": "Shipped",
        "amount": 1200
    },
    "ORD102": {
        "status": "Delivered",
        "amount": 800
    },
    "ORD103": {
        "status": "Processing",
        "amount": 1500
    },
    "ORD104": {
        "status": "Cancelled",
        "amount": 600
    }
}


def get_order_status(order_id: str):
    """Retrieve the status of a specific order."""

    order = ORDERS.get(order_id)

    if order is None:
        return {"error": "Order not found"}

    return {
        "order_id": order_id,
        "status": order["status"],
        "amount": order["amount"]
    }


def get_recent_orders(count: int):
    """Retrieve the most recent orders."""

    if count <= 0:
        return {"error": "Count must be positive"}

    recent_orders = list(ORDERS.items())[-count:]

    return [
        {
            "order_id": order_id,
            **details
        }
        for order_id, details in recent_orders
    ]


def track_delivery(order_id: str):
    """Track delivery of a specific order."""

    order = ORDERS.get(order_id)

    if order is None:
        return {"error": "Order not found"}

    return {
        "order_id": order_id,
        "delivery_status": order["status"]
    }
