
import json

from agent.runner import run_agent


test_queries = [
    "Mera order ORD103 ka status aur amount batao.",
    "Mera order ORD103 track karo.",
    "Mere last 2 orders dikhao."
]

for query in test_queries:

    print("\n" + "=" * 60)
    print("USER:", query)
    print("=" * 60)

    events = run_agent(query)

    for event in events:
        print(json.dumps(event, indent=4, ensure_ascii=False))
