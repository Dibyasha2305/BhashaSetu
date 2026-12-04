
from langchain_core.messages import HumanMessage, SystemMessage

from agent.graph import agent_graph


messages = [
    SystemMessage(
        content=(
            "You are BhashaSetu, a multilingual order assistant. "
            "Understand English, Hindi and Hinglish. "
            "Use the available tracking tool for delivery questions. "
            "Never invent order information. "
            "Answer naturally in the user's language."
        )
    ),
    HumanMessage(
        content="Mera order ORD103 track karo."
    )
]


# Execute the complete LangGraph workflow
result = agent_graph.invoke({
    "messages": messages
})


# Display the final response
print("\n--- LANGGRAPH EXECUTION RESULT ---")

for message in result["messages"]:

    if message.type == "ai" and not message.tool_calls:
        print(message.content)
