
from tools.tool_registry import execute_tool

result = execute_tool(
    "get_recent_orders",
    {"count": 3}
)

print(result)
