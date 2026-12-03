
ORDERS = {
    "ORD101": {
        "status": "Shipped",
        "amount": 1200,
        "delivery_status": "In Transit",
        "current_location": "Bhopal Sorting Facility",
        "estimated_delivery": "2026-12-05"
    },
    "ORD102": {
        "status": "Delivered",
        "amount": 800,
        "delivery_status": "Delivered",
        "current_location": "Customer Address",
        "estimated_delivery": "Delivered"
    },
    "ORD103": {
        "status": "Processing",
        "amount": 1500,
        "delivery_status": "Not Dispatched",
        "current_location": "Seller Warehouse",
        "estimated_delivery": "2026-12-07"
    },
    "ORD104": {
        "status": "Cancelled",
        "amount": 600,
        "delivery_status": "Cancelled",
        "current_location": None,
        "estimated_delivery": None
    }
}


def get_order_status(order_id: str):
    """Retrieve the overall status and amount of an order."""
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
            "status": details["status"],
            "amount": details["amount"]
        }
        for order_id, details in recent_orders
    ]


def track_delivery(order_id: str):
    """Retrieve delivery-specific tracking information."""
    order = ORDERS.get(order_id)

    if order is None:
        return {"error": "Order not found"}

    return {
        "order_id": order_id,
        "delivery_status": order["delivery_status"],
        "current_location": order["current_location"],
        "estimated_delivery": order["estimated_delivery"]
    }
