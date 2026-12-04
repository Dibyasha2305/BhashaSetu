
from datetime import datetime, timezone
from uuid import uuid4
from typing import Any


def create_execution_id() -> str:
    return str(uuid4())


def create_event(
    event_type: str,
    execution_id: str,
    **data: Any
) -> dict:

    return {
        "execution_id": execution_id,
        "type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **data
    }
