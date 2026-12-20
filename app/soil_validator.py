"""
FarmOS V1.3 - Soil Report Validation Engine

3SEV Ventures (OPC) Pvt. Ltd.

This module:
- Validates soil measurement structure.
- Checks supported laboratory units.
- Identifies missing measurements.
- Checks laboratory report metadata.
- Prevents unverified reports from being treated
  as approved laboratory evidence.

It does not alter property records.
"""

from datetime import date
from math import isfinite

from app.soil_intelligence import SOIL_PARAMETERS


# Supported reporting units for the prototype.
# These are not universal laboratory requirements.

ALLOWED_UNITS = {
    "ph": {None, ""},

    "ec": {"dS/m"},

    "organic_carbon": {"%"},

    "nitrogen": {"kg/ha", "mg/kg"},

    "phosphorus": {"kg/ha", "mg/kg"},

    "potassium": {"kg/ha", "mg/kg"},

    "sulphur": {"mg/kg", "ppm", "ppm (mg/kg)"},

    "zinc": {"mg/kg", "ppm", "ppm (mg/kg)"},

    "iron": {"mg/kg", "ppm", "ppm (mg/kg)"},

    "copper": {"mg/kg", "ppm", "ppm (mg/kg)"},

    "manganese": {"mg/kg", "ppm", "ppm (mg/kg)"},

    "boron": {"mg/kg", "ppm", "ppm (mg/kg)"},
}

def is_valid_number(value):
    """Reject booleans, nonnumbers and nonfinite values."""

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and isfinite(value)
    )


def validate_measurement(
    parameter: str,
    measurement: dict
) -> dict:
    """
    Validate one soil measurement.

    Does not assess agronomic sufficiency.
    """

    errors = []
    warnings = []

    if parameter not in SOIL_PARAMETERS:
        return {
            "valid": False,
            "errors": ["Unknown soil parameter."],
            "warnings": [],
        }

    if not isinstance(measurement, dict):
        return {
            "valid": False,
            "errors": ["Measurement must be a dictionary."],
            "warnings": [],
        }

    value = measurement.get("value")
    unit = measurement.get("unit")
    source = measurement.get("source")
    verified = measurement.get("verified")

    if verified not in (True, False):
        errors.append(
            "Verification flag must be true or false."
        )

    if value is None:
        if unit not in (None, ""):
            warnings.append(
                "Unit is present but measurement is missing."
            )

        return {
            "valid": not errors,
            "present": False,
            "errors": errors,
            "warnings": warnings,
        }

    if not is_valid_number(value):
        errors.append(
            "Measurement must be a finite number."
        )

    else:
        if parameter == "ph":
            if not 0 <= value <= 14:
                errors.append(
                    "Soil pH must be between 0 and 14."
                )

        elif value < 0:
            errors.append(
                "Measurement cannot be negative."
            )

    if unit not in ALLOWED_UNITS[parameter]:
        errors.append(
            f"Unsupported unit for {parameter}: {unit}"
        )

    if not isinstance(source, str) or (
        not source.strip()
        or source == "not_available"
    ):
        errors.append(
            "Measurement source is missing."
        )

    if verified is True:
        warnings.append(
            "Recorded verification flag requires "
            "independent evidence review."
        )

    if parameter in {"phosphorus", "potassium"}:
        warnings.append(
            "Check whether the laboratory reports "
            "elemental or oxide-based quantities."
        )

    return {
        "valid": not errors,
        "present": True,
        "errors": errors,
        "warnings": warnings,
    }


def validate_soil_report_v13(report: dict) -> dict:
    """
    Validate a complete FarmOS V1.3 soil report.

    Returns:
        - validation status
        - parameter completeness
        - errors and warnings
        - readiness for human review
    """

    errors = []
    warnings = []
    missing = []
    recorded = []

    if not isinstance(report, dict):
        return {
            "status": "invalid",
            "errors": ["Report must be a dictionary."],
            "warnings": [],
        }

    if report.get("soil_schema_version") != "1.3":
        errors.append("Unsupported soil schema version.")

    property_id = report.get("property_id")

    if not isinstance(property_id, str) or (
        not property_id.strip()
    ):
        errors.append("Missing property identifier.")

    metadata = report.get("report_metadata", {})

    if not isinstance(metadata, dict):
        errors.append("Invalid report metadata.")
        metadata = {}

    laboratory_name = metadata.get("laboratory_name")
    report_reference = metadata.get("report_reference")
    report_date = metadata.get("report_date")

    metadata_complete = True

    for field_name, field_value in (
        ("laboratory_name", laboratory_name),
        ("report_reference", report_reference),
        ("report_date", report_date),
    ):
        if not isinstance(field_value, str) or (
            not field_value.strip()
        ):
            warnings.append(
                f"Missing report metadata: {field_name}"
            )
            metadata_complete = False

    if isinstance(report_date, str) and report_date.strip():
        try:
            parsed_date = date.fromisoformat(report_date)

            if parsed_date > date.today():
                errors.append(
                    "Report date cannot be in the future."
                )

        except ValueError:
            errors.append("Invalid report date format.")

    measurements = report.get("measurements", {})

    if not isinstance(measurements, dict):
        errors.append(
            "Measurements must be a dictionary."
        )
        measurements = {}

    unknown_parameters = (
        set(measurements) - set(SOIL_PARAMETERS)
    )

    for parameter in sorted(unknown_parameters):
        errors.append(
            f"Unknown parameter: {parameter}"
        )

    for parameter in SOIL_PARAMETERS:

        measurement = measurements.get(parameter)

        if measurement is None:
            errors.append(
                f"Missing measurement structure: {parameter}"
            )
            missing.append(parameter)
            continue

        result = validate_measurement(
            parameter,
            measurement
        )

        if result.get("present"):
            recorded.append(parameter)
        else:
            missing.append(parameter)

        for error in result["errors"]:
            errors.append(
                f"{parameter}: {error}"
            )

        for warning in result["warnings"]:
            warnings.append(
                f"{parameter}: {warning}"
            )

    total = len(SOIL_PARAMETERS)

    completeness = round(
        len(recorded) / total * 100,
        1
    )

    ready_for_review = (
        not errors
        and metadata_complete
        and len(recorded) > 0
        and not any(
            isinstance(m, dict)
            and m.get("verified") is True
            for m in measurements.values()
        )
    )

    return {
        "status": "valid" if not errors else "invalid",

        "property_id": property_id,

        "total_parameters": total,

        "recorded_parameters": len(recorded),

        "missing_parameters": missing,

        "completeness_percentage": completeness,

        "metadata_complete": metadata_complete,

        "ready_for_human_review": ready_for_review,

        "laboratory_verified": False,

        "errors": errors,

        "warnings": warnings,
    }