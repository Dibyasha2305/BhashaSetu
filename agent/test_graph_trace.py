
from langchain_core.messages import HumanMessage, SystemMessage

from agent.graph import agent_graph


messages = [
    SystemMessage(
        content=(
            "You are BhashaSetu, a multilingual order assistant. "
            "Understand English, Hindi and Hinglish. "
            "Use the tracking tool for delivery questions. "
            "Never invent order information."
        )
    ),
    HumanMessage(
        content="Mera order ORD103 track karo."
    )
]


print("\n========== BHASHASETU AGENT TRACE ==========\n")

# Stream actual LangGraph execution
for update in agent_graph.stream(
    {"messages": messages},
    stream_mode="updates"
):

    for node_name, node_output in update.items():

        print(f"\n[NODE] {node_name.upper()}")

        new_messages = node_output.get("messages", [])

        for message in new_messages:

            # Agent requested a tool
            if message.type == "ai" and message.tool_calls:

                for tool_call in message.tool_calls:
                    print("[ACTION] Tool selected:", tool_call["name"])
                    print("[ARGUMENTS]", tool_call["args"])

            # Tool executed
            elif message.type == "tool":

                print("[TOOL RESULT]", message.content)

            # Agent generated final response
            elif message.type == "ai":

                print("[FINAL RESPONSE]", message.content)

print("\n========== EXECUTION COMPLETE ==========\n")
