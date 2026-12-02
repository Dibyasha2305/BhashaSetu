
from tools.mock_tools import (
    get_order_status,
    get_recent_orders,
    track_delivery
)

TOOL_REGISTRY = {
    "get_order_status": get_order_status,
    "get_recent_orders": get_recent_orders,
    "track_delivery": track_delivery
}


def execute_tool(tool_name: str, arguments: dict):

    if tool_name not in TOOL_REGISTRY:
        return {"error": "Unknown tool"}

    tool_function = TOOL_REGISTRY[tool_name]

    return tool_function(**arguments)
