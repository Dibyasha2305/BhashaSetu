
EVALUATION_CASES = [
    {
        "id": "EN_01",
        "language": "English",
        "message": "Track order ORD101",
        "expected_tool": "track_order_delivery",
        "expected_keywords": ["ORD101", "Bhopal Sorting Facility"],
    },
    {
        "id": "EN_02",
        "language": "English",
        "message": "Check the status of ORD102",
        "expected_tool": "check_order_status",
        "expected_keywords": ["ORD102", "Delivered"],
    },
    {
        "id": "EN_03",
        "language": "English",
        "message": "Show my recent orders",
        "expected_tool": "get_customer_recent_orders",
        "expected_keywords": ["ORD101", "ORD102", "ORD103"],
    },
    {
        "id": "HI_01",
        "language": "Hindi",
        "message": "मेरा ORD101 कहाँ पहुँचा है?",
        "expected_tool": "track_order_delivery",
        "expected_keywords": ["ORD101", "Bhopal Sorting Facility"],
    },
   {
    "id": "HI_02",
    "language": "Hindi",
    "message": "ORD104 का स्टेटस बताओ",
    "expected_tool": "check_order_status",
    "expected_keywords": ["ORD104", "cancel"],
},
    {
        "id": "HI_03",
        "language": "Hindi",
        "message": "मेरे हाल के ऑर्डर दिखाओ",
        "expected_tool": "get_customer_recent_orders",
        "expected_keywords": ["ORD101", "ORD104"],
    },
    {
        "id": "HINGLISH_01",
        "language": "Hinglish",
        "message": "Mera ORD103 track karo",
        "expected_tool": "track_order_delivery",
        "expected_keywords": ["ORD103", "Seller Warehouse"],
    },
    {
        "id": "HINGLISH_02",
        "language": "Hinglish",
        "message": "ORD104 ka status batao",
        "expected_tool": "check_order_status",
        "expected_keywords": ["ORD104", "cancel"],
    },
    {
        "id": "HINGLISH_03",
        "language": "Hinglish",
        "message": "Mere recent orders dikhao",
        "expected_tool": "get_customer_recent_orders",
        "expected_keywords": ["ORD101", "ORD102", "ORD103"],
    },
    {
        "id": "MEMORY_01",
        "language": "Hinglish",
        "messages": [
            "Mera ORD103 track karo",
            "Aur kab tak aayega?"
        ],
        "expected_tool": "track_order_delivery",
        "expected_keywords": ["ORD103", "7 December 2026"],
    },
    {
        "id": "AMBIGUOUS_01",
        "language": "Hinglish",
        "message": "Mera order kab aayega?",
        "expected_tool": None,
        "expected_keywords": ["order"],
    },
    {
        "id": "MEMORY_02",
        "language": "English",
        "messages": [
            "Track order ORD104",
            "Will it be delivered?"
        ],
        "expected_tool": "track_order_delivery",
        "expected_keywords": ["ORD104", "cancelled"],
    },
]
