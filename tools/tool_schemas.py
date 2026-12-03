
TOOL_SCHEMAS = [
    {
        "name": "get_order_status",
        "description": (
            "Get the overall status and total amount of a specific order. "
            "Use this when the user asks whether an order is processing, "
            "shipped, delivered, or cancelled."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "order_id": {
                    "type": "STRING",
                    "description": "The unique order ID, for example ORD101."
                }
            },
            "required": ["order_id"]
        }
    },
    {
        "name": "get_recent_orders",
        "description": (
            "Retrieve a specified number of the user's most recent orders. "
            "Use this when the user asks to see or list recent orders."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "count": {
                    "type": "INTEGER",
                    "description": "Number of recent orders to retrieve."
                }
            },
            "required": ["count"]
        }
    },
    {
        "name": "track_delivery",
        "description": (
            "Get delivery-specific tracking information for an order, "
            "including delivery status, current location, and estimated "
            "delivery date. Use this when the user asks where a package is, "
            "or asks to track its delivery."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "order_id": {
                    "type": "STRING",
                    "description": "The unique order ID, for example ORD101."
                }
            },
            "required": ["order_id"]
        }
    }
]
