"""
FarmOS V1.3 - Soil Intelligence
3SEV Ventures (OPC) Pvt. Ltd.

Stage 1: Soil laboratory data schema and validation.

Development rules:
- Never invent laboratory measurements.
- Preserve reported measurement units.
- Do not mark unreviewed data as verified.
- Do not modify existing property records.
"""

from datetime import date
from math import isfinite


SOIL_PARAMETERS = {
    "ph": "Soil pH",
    "ec": "Electrical Conductivity",
    "organic_carbon": "Organic Carbon",
    "nitrogen": "Nitrogen",
    "phosphorus": "Phosphorus",
    "potassium": "Potassium",
    "sulphur": "Sulphur",
    "zinc": "Zinc",
    "iron": "Iron",
    "copper": "Copper",
    "manganese": "Manganese",
    "boron": "Boron",
}


def create_soil_report(
    property_id: str,
    laboratory_name: str = "",
    report_date: str = "",
    report_reference: str = "",
) -> dict:
    """
    Create an empty, unverified soil laboratory report.

    This does not create or modify any property record.
    """

    measurements = {}

    for parameter, label in SOIL_PARAMETERS.items():

        measurements[parameter] = {
            "label": label,
            "value": None,
            "unit": None,
            "source": "not_available",
            "verified": False,
        }

    return {
        "soil_schema_version": "1.3",

        "property_id": property_id,

        "report_metadata": {
            "laboratory_name": laboratory_name,
            "report_date": report_date,
            "report_reference": report_reference,
        },

        "measurements": measurements,

        "verification": {
            "status": "awaiting_report",
            "reviewed": False,
        },
    }


def validate_soil_report(report: dict) -> dict:
    """
    Validate report structure and measurement values.

    This function checks data consistency.
    It does not verify laboratory authenticity.
    """

    errors = []
    warnings = []

    if not isinstance(report, dict):
        return {
            "status": "invalid",
            "errors": ["Report must be a dictionary."],
            "warnings": [],
        }

    if report.get("soil_schema_version") != "1.3":
        errors.append("Unsupported soil schema version.")

    property_id = report.get("property_id")

    if not isinstance(property_id, str) or not property_id.strip():
        errors.append("Missing property identifier.")

    metadata = report.get("report_metadata", {})

    if not isinstance(metadata, dict):
        errors.append("Invalid report metadata.")
        metadata = {}

    if not metadata.get("laboratory_name"):
        warnings.append("Laboratory name is missing.")

    if not metadata.get("report_reference"):
        warnings.append("Laboratory report reference is missing.")

    report_date = metadata.get("report_date")

    if report_date:
        try:
            parsed_date = date.fromisoformat(report_date)

            if parsed_date > date.today():
                errors.append(
                    "Laboratory report date cannot be in the future."
                )

        except (TypeError, ValueError):
            errors.append(
                "Invalid report date. Expected YYYY-MM-DD."
            )
    else:
        warnings.append("Laboratory report date is missing.")

    measurements = report.get("measurements", {})

    if not isinstance(measurements, dict):
        errors.append("Measurements must be a dictionary.")
        measurements = {}

    unknown_parameters = (
        set(measurements) - set(SOIL_PARAMETERS)
    )

    if unknown_parameters:
        errors.append(
            "Unknown soil parameters: "
            + ", ".join(sorted(unknown_parameters))
        )

    for parameter in SOIL_PARAMETERS:

        measurement = measurements.get(parameter)

        if not isinstance(measurement, dict):
            errors.append(
                f"Missing or invalid parameter: {parameter}"
            )
            continue

        value = measurement.get("value")
        unit = measurement.get("unit")

        if value is None:
            if unit not in (None, ""):
                warnings.append(
                    f"{parameter}: Unit recorded without a value."
                )
            continue

        if isinstance(value, bool) or not isinstance(
            value, (int, float)
        ):
            errors.append(
                f"{parameter}: Measurement must be numeric."
            )
            continue

        if not isfinite(value):
            errors.append(
                f"{parameter}: Measurement must be finite."
            )
            continue

        if parameter == "ph":
            if not 0 <= value <= 14:
                errors.append(
                    "Soil pH must be between 0 and 14."
                )
        elif value < 0:
            errors.append(
                f"{parameter}: Negative measurement is invalid."
            )

        if parameter != "ph":
            if not isinstance(unit, str) or not unit.strip():
                errors.append(
                    f"{parameter}: Measurement unit is required."
                )

        if not measurement.get("source") or (
            measurement.get("source") == "not_available"
        ):
            errors.append(
                f"{parameter}: Measurement source is required."
            )

        if measurement.get("verified") is True:
            warnings.append(
                f"{parameter}: Verification requires "
                "separate supporting evidence."
            )

    return {
        "status": "valid" if not errors else "invalid",
        "property_id": property_id,
        "errors": errors,
        "warnings": warnings,
    }