
from langchain_core.tools import tool

from tools.mock_tools import (
    get_order_status,
    get_recent_orders,
    track_delivery
)


@tool
def check_order_status(order_id: str) -> dict:
    """Get the overall status and amount of an order."""
    return get_order_status(order_id)


@tool
def get_customer_recent_orders(count: int) -> list:
    """Retrieve the most recent orders for a customer."""
    return get_recent_orders(count)


@tool
def track_order_delivery(order_id: str) -> dict:
    """Get delivery tracking information for an order."""
    return track_delivery(order_id)


# All tools available to the BhashaSetu agent
ORDER_TOOLS = [
    check_order_status,
    get_customer_recent_orders,
    track_order_delivery
]
