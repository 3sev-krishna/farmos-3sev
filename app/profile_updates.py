"""
FarmOS V1.2
Controlled Property Updates

Local development utility.
Not exposed as an ADK tool.
"""

from datetime import datetime, timezone
from pathlib import Path
import json
import re
import sys

from app.property_store import (
    load_properties,
    save_properties,
)


ALLOWED_FIELDS = {
    "plantation_objectives",
    "notes",
}

MAX_LENGTH = 1000


def update_property(
    property_id: str,
    field: str,
    value: str,
) -> dict:

    if property_id != "PC-GOA-001":
        return {
            "status": "error",
            "message": "Only the demonstration property is enabled."
        }

    if field not in ALLOWED_FIELDS:
        return {
            "status": "error",
            "message": "Field is not approved for modification."
        }

    if not isinstance(value, str):
        return {
            "status": "error",
            "message": "Value must be text."
        }

    value = value.strip()

    if not value or len(value) > MAX_LENGTH:
        return {
            "status": "error",
            "message": "Value must contain 1 to 1000 characters."
        }

    data = load_properties()

    if property_id not in data:
        return {
            "status": "not_found",
            "property_id": property_id
        }

    profile = data[property_id]

    old_value = profile.get(field)

    timestamp = datetime.now(
        timezone.utc
    ).isoformat()

    # Existing flat field remains compatible with Stage 1.
    profile[field] = value

    # Keep the structured plantation profile synchronized.
    if field == "plantation_objectives":
        profile.setdefault(
            "plantation_profile", {}
        )["objectives"] = value

    audit = {
        "timestamp_utc": timestamp,
        "field": field,
        "old_value": old_value,
        "new_value": value,
        "source": "local_operator_input",
    }

    profile.setdefault(
        "update_history", []
    ).append(audit)

    save_properties(data)

    return {
        "status": "success",
        "property_id": property_id,
        "updated_field": field,
        "timestamp_utc": timestamp,
    }


if __name__ == "__main__":

    if len(sys.argv) != 4:
        print(
            "Usage: python -m app.profile_updates "
            "PROPERTY_ID FIELD VALUE"
        )
        raise SystemExit(1)

    result = update_property(
        sys.argv[1],
        sys.argv[2],
        sys.argv[3],
    )

    print(json.dumps(result, indent=2))