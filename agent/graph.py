
from langgraph.graph import StateGraph, START, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import InMemorySaver

from langchain_core.messages import SystemMessage

from agent.model import llm
from agent.tools import ORDER_TOOLS


# Register tools
tools = ORDER_TOOLS
llm_with_tools = llm.bind_tools(tools)


# System instructions
SYSTEM_PROMPT = """
You are BhashaSetu, a multilingual order assistant.

Understand and respond in English, Hindi and Hinglish.
Always respond in the user's language.

AVAILABLE TOOLS:
1. check_order_status: Get overall order status and amount.
2. get_customer_recent_orders: Retrieve recent orders.
3. track_order_delivery: Get delivery status, location and estimated date.

RULES:
1. Always use tools for order-related factual information.
2. Never invent order information.
3. If the user provides an order ID, use that exact ID.
4. If the user explicitly asks for their recent orders, use get_customer_recent_orders.
5. If the user says only "my order", "mera order", or asks an ambiguous
   question without specifying an order ID, ask which order they mean.
6. Do NOT automatically select the first or most recent order for an
   ambiguous request.
7. Use conversation history to resolve references like "it", "that order",
   "iska", and "uska" ONLY within the current conversation.
8. Never use order context from another conversation.
9. If an order is cancelled, clearly communicate that it will not be delivered.
10. Keep responses concise and conversational.
11. When answering a follow-up about an order, explicitly mention
    the order ID in your response whenever it is known.
"""


# Agent node
def agent_node(state: MessagesState):

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        *state["messages"]
    ]

    response = llm_with_tools.invoke(messages)

    return {"messages": [response]}


# Build graph
builder = StateGraph(MessagesState)

builder.add_node("agent", agent_node)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "agent")

builder.add_conditional_edges(
    "agent",
    tools_condition
)

builder.add_edge("tools", "agent")


# Enable conversation memory
memory = InMemorySaver()

agent_graph = builder.compile(
    checkpointer=memory
)
