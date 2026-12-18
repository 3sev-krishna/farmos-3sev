"""
FarmOS V1.2 - Land Intelligence Profile
3SEV Ventures (OPC) Pvt. Ltd.

Local JSON-based property storage prototype.
Not intended for multi-user production deployment.
"""

import json
import os
import tempfile
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "local_data"
DATA_FILE = DATA_DIR / "properties.json"


def load_properties() -> dict:
    """Load all stored property profiles."""

    if not DATA_FILE.exists():
        return {}

    with DATA_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Invalid property database format")

    return data


def save_properties(data: dict) -> None:
    """Save property records using a temporary file."""

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=DATA_DIR,
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            json.dump(data, temporary_file, indent=2)
            temporary_path = Path(temporary_file.name)

        os.replace(temporary_path, DATA_FILE)

    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def create_property(profile: dict) -> dict:
    """Create a new property without overwriting existing records."""

    property_id = profile.get("property_id")

    if not isinstance(property_id, str) or not property_id.strip():
        return {
            "status": "error",
            "message": "Valid property_id is required."
        }

    if not isinstance(profile.get("property_name"), str):
        return {
            "status": "error",
            "message": "Property name is required."
        }

    data = load_properties()

    if property_id in data:
        return {
            "status": "error",
            "message": "Property already exists."
        }

    data[property_id] = profile

    save_properties(data)

    return {
        "status": "success",
        "property_id": property_id,
        "message": "Property created successfully."
    }


def get_property(property_id: str) -> dict:
    """Retrieve a stored property profile by ID."""

    data = load_properties()

    if property_id not in data:
        return {
            "status": "not_found",
            "property_id": property_id
        }

    return {
        "status": "success",
        "property": data[property_id]
    }


def update_property_field(
    property_id: str,
    field: str,
    value: str
) -> dict:
    """Update an approved non-verified profile field."""

    allowed_fields = {
        "plantation_objectives",
        "notes",
    }

    if field not in allowed_fields:
        return {
            "status": "error",
            "message": "This field cannot be modified."
        }

    data = load_properties()

    if property_id not in data:
        return {
            "status": "not_found",
            "property_id": property_id
        }

    data[property_id][field] = value

    save_properties(data)

    return {
        "status": "success",
        "property_id": property_id,
        "updated_field": field
    }