
import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage
)

from agent.model import llm
from agent.tools import track_order_delivery


# 1. Give the tool to Gemini
llm_with_tools = llm.bind_tools([
    track_order_delivery
])


# 2. User request
messages = [
    SystemMessage(
        content=(
            "You are BhashaSetu, a multilingual order assistant. "
            "Understand English, Hindi and Hinglish. "
            "For delivery tracking, use the available tool. "
            "Never invent tracking information."
        )
    ),
    HumanMessage(
        content="Mera order ORD103 track karo."
    )
]


# 3. Ask Gemini to decide what to do
response = llm_with_tools.invoke(messages)

print("\n--- GEMINI TOOL CALL ---")
print(response.tool_calls)


# 4. Execute the requested tool
tool_messages = []

for tool_call in response.tool_calls:

    if tool_call["name"] == track_order_delivery.name:

        result = track_order_delivery.invoke(
            tool_call["args"]
        )

        print("\n--- ACTUAL TOOL RESULT ---")
        print(result)

        tool_messages.append(
            ToolMessage(
                content=json.dumps(result),
                tool_call_id=tool_call["id"]
            )
        )


# 5. Send the tool result back to Gemini
if tool_messages:

    final_response = llm.invoke(
        messages + [response] + tool_messages
    )

    print("\n--- FINAL RESPONSE ---")
    print(final_response.content)

else:
    print("\nGemini did not request a tool.")
    print(response.content)
