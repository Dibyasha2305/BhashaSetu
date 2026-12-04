
from agent.tools import track_order_delivery

print("Tool name:", track_order_delivery.name)
print("Tool description:", track_order_delivery.description)
print("Tool arguments:", track_order_delivery.args)

result = track_order_delivery.invoke({
    "order_id": "ORD103"
})

print("\nTool execution result:")
print(result)
