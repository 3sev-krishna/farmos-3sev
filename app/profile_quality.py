"""
FarmOS V1.2
Land Data Completeness Assessment
"""

from app.property_store import get_property


def _recorded(value):
    """Return True when a meaningful value exists."""

    if isinstance(value, dict) and "value" in value:
        value = value["value"]

    if value is None:
        return False

    if isinstance(value, str):
        return bool(value.strip())

    if isinstance(value, (list, dict)):
        return bool(value)

    return True


def assess_property_completeness(property_id: str) -> dict:
    """
    Assess how many essential land information fields
    have been recorded for a property.

    Args:
        property_id: FarmOS property identifier.
    """

    result = get_property(property_id)

    if result["status"] != "success":
        return result

    profile = result["property"]

    location = profile.get("location_profile", {})
    land = profile.get("land_profile", {})
    soil = profile.get("soil_laboratory", {})
    water = profile.get("water_profile", {})
    plantation = profile.get("plantation_profile", {})

    fields = {
        "land_area": land.get("area_acres"),
        "soil_type": land.get("soil_type"),
        "gps_latitude": location.get("gps_latitude"),
        "gps_longitude": location.get("gps_longitude"),
        "soil_ph": soil.get("ph"),
        "soil_depth": land.get("soil_depth_m"),
        "drainage": land.get("drainage"),
        "water_availability": water.get(
            "dry_season_availability"
        ),
        "plantation_objective": plantation.get(
            "objectives"
        ),
        "proposed_crops": plantation.get(
            "proposed_crops"
        ),
    }

    completed = []
    missing = []

    for name, value in fields.items():

        if _recorded(value):
            completed.append(name)
        else:
            missing.append(name)

    total = len(fields)

    percentage = round(
        (len(completed) / total) * 100,
        1
    )

    return {
        "status": "success",
        "property_id": property_id,
        "assessment": "data_completeness",
        "score_percentage": percentage,
        "recorded_fields": len(completed),
        "total_fields": total,
        "completed": completed,
        "missing": missing,
        "disclaimer": (
            "Completeness measures recorded information, "
            "not scientific verification or crop suitability."
        ),
    }