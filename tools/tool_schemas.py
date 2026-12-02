
# BhashaSetu
# Tool Schemas for LLM Integration

TOOL_SCHEMAS = [

    {
        "name": "get_order_status",
        "description": "Retrieve the status and amount of a specific order.",
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Unique ID of the order."
                }
            },
            "required": ["order_id"]
        }
    },

    {
        "name": "get_recent_orders",
        "description": "Retrieve the most recent orders.",
        "parameters": {
            "type": "object",
            "properties": {
                "count": {
                    "type": "integer",
                    "description": "Number of recent orders to retrieve."
                }
            },
            "required": ["count"]
        }
    },

    {
        "name": "track_delivery",
        "description": "Track the delivery status of a specific order.",
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Unique ID of the order to track."
                }
            },
            "required": ["order_id"]
        }
    }

]
