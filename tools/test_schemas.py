
import json

from tools.tool_schemas import TOOL_SCHEMAS

print("BHASHASETU - AVAILABLE TOOLS")
print("=" * 40)

for tool in TOOL_SCHEMAS:
    print(f"\nTool: {tool['name']}")
    print(f"Description: {tool['description']}")

    print("Parameters:")
    print(
        json.dumps(
            tool["parameters"],
            indent=4
        )
    )
