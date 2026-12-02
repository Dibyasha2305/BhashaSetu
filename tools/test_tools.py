from tools.mock_tools import (
    get_order_status,
    get_recent_orders,
    track_delivery
)

print(get_order_status("ORD101"))

print(get_recent_orders(3))

print(track_delivery("ORD102"))