"""
FarmOS V1.3 - Stage 5A
Soil Data Integration Eligibility

3SEV Ventures (OPC) Pvt. Ltd.

Purpose:
- Inspect reviewed laboratory reports.
- Validate source document integrity.
- Check soil measurements.
- Check property identity.
- Identify whether integration is permitted.
- Produce a read-only integration preview.

Important:
This module DOES NOT update the property database.

Production approval requires authenticated human
review and independent document provenance checks.
"""

import json
import sys

from app.property_store import get_property
from app.soil_review import load_review, check_source
from app.soil_validator import validate_soil_report_v13


def assess_integration(
    review_filename: str,
) -> dict:
    """
    Assess whether soil measurements can be
    considered for integration into a property.

    Returns an integration preview and the reasons
    integration is blocked.
    """

    _, data = load_review(review_filename)

    property_id = data.get("property_id")

    property_result = get_property(property_id)

    if property_result.get("status") != "success":
        return {
            "status": "blocked",
            "property_id": property_id,
            "reasons": [
                "The target property does not exist."
            ],
        }

    profile = property_result["property"]

    report = data.get("report", {})

    validation = validate_soil_report_v13(report)

    decision = data.get("review_decision")

    classification = data.get(
        "document_classification",
        "unknown",
    )

    reasons = []

    if not check_source(data):
        reasons.append(
            "Original PDF is missing or its "
            "SHA-256 fingerprint has changed."
        )

    if report.get("property_id") != property_id:
        reasons.append(
            "Report property ID does not match "
            "the review record."
        )

    if profile.get("property_id") != property_id:
        reasons.append(
            "Stored property identity mismatch."
        )

    if validation["status"] != "valid":
        reasons.append(
            "The soil report failed validation."
        )

    if validation["recorded_parameters"] == 0:
        reasons.append(
            "The soil report contains no measurements."
        )

    if not validation["metadata_complete"]:
        reasons.append(
            "Laboratory metadata is incomplete."
        )

    if classification == "synthetic_test_report":
        reasons.append(
            "Synthetic laboratory reports cannot "
            "be integrated as genuine measurements."
        )

    if classification != "genuine_lab_report":
        reasons.append(
            "Document is not classified as a "
            "genuine laboratory report candidate."
        )

    if not isinstance(decision, dict):
        reasons.append(
            "No human review decision is recorded."
        )

    elif decision.get("decision") != "approve":
        reasons.append(
            "Human extraction approval is missing."
        )

    # Stage 5A intentionally lacks an authenticated
    # laboratory-origin and reviewer verification system.
    # This prevents every actual database write.
    reasons.append(
        "Independent laboratory provenance and "
        "authenticated reviewer authorization "
        "have not yet been implemented."
    )

    measurements = {}

    for parameter, measurement in report.get(
        "measurements", {}
    ).items():

        if measurement.get("value") is not None:

            measurements[parameter] = {
                "value": measurement.get("value"),
                "unit": measurement.get("unit"),
                "source": measurement.get("source"),
                "verified": False,
                "original_text": measurement.get(
                    "original_text"
                ),
            }

    return {
        "status": "blocked",
        "property_id": property_id,
        "property_name": profile.get("property_name"),
        "document_classification": classification,
        "validation_status": validation["status"],
        "measurements_available": len(measurements),
        "integration_allowed": False,
        "database_updated": False,
        "reasons": reasons,
        "preview": measurements,
    }


if __name__ == "__main__":

    if len(sys.argv) != 2:
        raise SystemExit(
            "Usage: python -m app.soil_integration "
            "REVIEW_FILENAME"
        )

    result = assess_integration(sys.argv[1])

    print(
        json.dumps(
            result,
            indent=2,
            ensure_ascii=False,
        )
    )