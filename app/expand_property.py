"""
FarmOS V1.2 - Land Intelligence Schema Expansion
3SEV Ventures (OPC) Pvt. Ltd.

Expands an existing demonstration property profile.
Preserves existing records and does not invent measurements.
"""

from app.property_store import (
    load_properties,
    save_properties,
)


PROPERTY_ID = "PC-GOA-001"


def field(value=None, source="not_available", verified=False):
    """Create a value with its evidence status."""
    return {
        "value": value,
        "source": source,
        "verified": verified,
    }


def merge_missing(existing, template):
    """
    Add missing schema fields without replacing existing values.
    """
    for key, value in template.items():

        if key not in existing:
            existing[key] = value

        elif isinstance(existing[key], dict) and isinstance(value, dict):
            merge_missing(existing[key], value)

    return existing


def expand_property():

    data = load_properties()

    if PROPERTY_ID not in data:
        return {
            "status": "error",
            "message": "Property PC-GOA-001 does not exist."
        }

    profile = data[PROPERTY_ID]

    expanded = {

        "schema_version": "1.2",

        "identity": {
            "property_id": PROPERTY_ID,
            "property_name": "Pavan Celeste Model Farm",
            "project_name": "Pavan Celeste",
            "property_type": "demonstration_model"
        },

        "location_profile": {
            "village": "Mollem",
            "state": "Goa",
            "country": "India",

            "gps_latitude": field(),
            "gps_longitude": field(),

            "elevation_m": field(),
            "location_verified": False
        },

        "land_profile": {
            "area_acres": field(
                1.0,
                "model_design",
                False
            ),

            "soil_type": field(
                "red lateritic",
                "user_reported",
                False
            ),

            "soil_depth_m": field(),
            "slope_percentage": field(),

            "drainage": field(),
            "waterlogging_risk": field(),

            "land_use_status": field()
        },

        "soil_laboratory": {
            "ph": field(),
            "electrical_conductivity": field(),
            "organic_carbon": field(),

            "nitrogen": field(),
            "phosphorus": field(),
            "potassium": field(),

            "test_date": None,
            "laboratory_name": None,
            "report_reference": None,

            "verified": False
        },

        "water_profile": {
            "water_source": field(),
            "dry_season_availability": field(),

            "irrigation_type": field(),
            "water_quality": field(),

            "storage_capacity_litres": field()
        },

        "plantation_profile": {
            "objectives": (
                "Develop a sustainable one-acre model farm"
            ),

            "proposed_crops": [
                {
                    "crop": "Mango",
                    "status": "under_evaluation"
                }
            ],

            "plantation_plan_verified": False
        },

        "digital_twin": {
            "url": "https://modelfarm.3sev.in",
            "reference_type": "model_farm",

            "live_integration": False,
            "site_measurements_verified": False
        },

        "verification": {
            "overall_status": "preliminary",

            "soil_report_available": False,
            "gps_verified": False,
            "field_survey_completed": False,

            "remarks": (
                "Demonstration land profile. "
                "Site measurements require verification."
            )
        }
    }

    data[PROPERTY_ID] = merge_missing(profile, expanded)

    save_properties(data)

    return {
        "status": "success",
        "property_id": PROPERTY_ID,
        "schema_version": data[PROPERTY_ID]["schema_version"],
        "message": "Land Intelligence Schema expanded."
    }


if __name__ == "__main__":
    print(expand_property())