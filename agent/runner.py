
import json

from langchain_core.messages import HumanMessage

from agent.graph import agent_graph
from agent.events import create_event, create_execution_id


def run_agent(user_input: str, thread_id: str):

    execution_id = create_execution_id()
    events = []

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    try:

        for update in agent_graph.stream(
            {"messages": [HumanMessage(content=user_input)]},
            config=config,
            stream_mode="updates"
        ):

            for node_name, node_output in update.items():

                if node_name == "agent":

                    for message in node_output.get("messages", []):

                        for tool_call in message.tool_calls:

                            events.append(
                                create_event(
                                    "tool_start",
                                    execution_id,
                                    tool=tool_call["name"],
                                    arguments=tool_call["args"]
                                )
                            )

                        if not message.tool_calls:

                            events.append(
                                create_event(
                                    "agent_response",
                                    execution_id,
                                    response=message.text
                                )
                            )

                elif node_name == "tools":

                    for message in node_output.get("messages", []):

                        try:
                            result = json.loads(message.content)
                        except (TypeError, json.JSONDecodeError):
                            result = message.content

                        events.append(
                            create_event(
                                "tool_complete",
                                execution_id,
                                tool=message.name,
                                result=result
                            )
                        )

        events.append(
            create_event(
                "agent_complete",
                execution_id,
                status="success"
            )
        )

    except Exception as error:

        events.append(
            create_event(
                "agent_error",
                execution_id,
                error=str(error)
            )
        )

    return events
