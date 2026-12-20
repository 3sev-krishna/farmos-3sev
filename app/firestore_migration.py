"""
FarmOS V1.3 - Firestore Property Migration

3SEV Ventures (OPC) Pvt. Ltd.

Migrates the non-sensitive Pavan Celeste
demonstration profile into Firestore.

Synthetic laboratory measurements are excluded.
Existing Firestore documents are never overwritten.
"""

import json
import sys

from google.cloud.exceptions import Conflict

from app.property_store import get_property
from app.firestore_store import (
    get_firestore_client,
    get_cloud_property,
)


PROPERTY_ID = "PC-GOA-001"


def prepare_migration():
    """Prepare an allowlisted demonstration profile."""

    result = get_property(PROPERTY_ID)

    if result["status"] != "success":
        raise ValueError(
            "Local property record not found."
        )

    local = result["property"]

    # Validate the local record before migration.
    if local.get("property_id") != PROPERTY_ID:
        raise ValueError("Property ID mismatch.")

    if local.get("schema_version") != "1.2":
        raise ValueError(
            "Expected FarmOS V1.2 property schema."
        )

    identity = local.get("identity", {})
    location = local.get("location_profile", {})
    land = local.get("land_profile", {})
    plantation = local.get("plantation_profile", {})
    twin = local.get("digital_twin", {})

    if identity.get("property_id") != PROPERTY_ID:
        raise ValueError("Identity section mismatch.")

    if identity.get("property_name") != "Pavan Celeste Model Farm":
        raise ValueError("Unexpected property name.")

    if location.get("village") != "Mollem":
        raise ValueError("Unexpected village.")

    if location.get("state") != "Goa":
        raise ValueError("Unexpected state.")

    if land.get("area_acres", {}).get("value") != 1.0:
        raise ValueError("Unexpected land area.")

    if land.get("soil_type", {}).get("value") != "red lateritic":
        raise ValueError("Unexpected soil type.")

    # Build a minimal, allowlisted cloud record.
    # Do not copy the complete local database.
    profile = {
        "property_id": PROPERTY_ID,

        "property_name": "Pavan Celeste Model Farm",

        "schema_version": "1.3",

        "property_type": "demonstration_model",

        "location": {
            "village": "Mollem",
            "state": "Goa",
            "country": "India",
            "gps_latitude": None,
            "gps_longitude": None,
            "verified": False,
        },

        "land": {
            "area_acres": 1.0,
            "area_source": "model_design",
            "area_verified": False,

            "soil_type": "red lateritic",
            "soil_source": "user_reported",
            "soil_verified": False,

            "soil_depth_m": None,
            "drainage": None,
        },

        "soil_laboratory": {
            "ph": {
                "value": None,
                "unit": None,
                "verified": False,
            },

            "report_id": None,
            "laboratory_name": None,
            "verification_status": "not_verified",
        },

        "water": {
            "source": None,
            "dry_season_availability": None,
            "verified": False,
        },

        "plantation": {
            "objectives": plantation.get("objectives"),
            "proposed_crops": plantation.get(
                "proposed_crops", []
            ),
        },

        "digital_twin": {
            "url": twin.get("url"),
            "live_integration": False,
        },

        "active_soil_report_id": None,

        "migration": {
            "source": "local_farmos_v1_2",
            "demonstration_only": True,
            "synthetic_reports_excluded": True,
        },
    }

    if profile["digital_twin"]["url"] != "https://modelfarm.3sev.in":
        raise ValueError("Unexpected digital twin reference.")

    return profile


def migrate_property():
    """Create the Firestore record without overwriting."""

    profile = prepare_migration()

    db = get_firestore_client()

    reference = (
        db.collection("properties")
        .document(PROPERTY_ID)
    )

    try:
        reference.create(profile)

    except Conflict:
        return {
            "status": "already_exists",
            "property_id": PROPERTY_ID,
            "message": "Existing Firestore record preserved.",
        }

    return {
        "status": "success",
        "property_id": PROPERTY_ID,
        "message": "Demonstration property migrated.",
    }


def verify_migration():
    """Compare the cloud record with our migration payload."""

    expected = prepare_migration()

    result = get_cloud_property(PROPERTY_ID)

    if result["status"] != "success":
        return {
            "status": "failed",
            "message": "Cloud property not found.",
        }

    actual = result["property"]

    if actual != expected:
        return {
            "status": "failed",
            "message": "Cloud record differs from migration payload.",
        }

    return {
        "status": "success",
        "property_id": PROPERTY_ID,
        "message": "Cloud property matches migration payload.",
    }


if __name__ == "__main__":

    if len(sys.argv) != 2:
        raise SystemExit(
            "Usage: python -m app.firestore_migration "
            "preview|migrate|verify"
        )

    action = sys.argv[1]

    if action == "preview":
        result = prepare_migration()

    elif action == "migrate":
        result = migrate_property()

    elif action == "verify":
        result = verify_migration()

    else:
        raise SystemExit("Unknown action.")

    print(json.dumps(result, indent=2))