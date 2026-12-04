
from agent.runner import run_agent


# Same thread ID = same conversation
THREAD_ID = "bhashasetu_test_001"


print("\n--- CONVERSATION: TURN 1 ---")

events = run_agent(
    "Mera order ORD103 track karo.",
    THREAD_ID
)

for event in events:
    print(event)


print("\n--- CONVERSATION: TURN 2 ---")

events = run_agent(
    "Aur kab tak aayega?",
    THREAD_ID
)

for event in events:
    print(event)
