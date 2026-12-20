"""
FarmOS V1.3 - Stage 5B
Controlled Soil Integration Policy

3SEV Ventures (OPC) Pvt. Ltd.

This module determines whether a reviewed soil report
satisfies the prerequisites for property integration.

It does NOT authenticate reviewers.
It does NOT verify laboratories.
It does NOT update property records.
"""

from pathlib import Path

from app.property_store import get_property
from app.soil_review import load_review, check_source
from app.soil_validator import validate_soil_report_v13


REQUIRED_VERIFICATION_FIELDS = (
    "laboratory_identity_verified",
    "report_authenticity_verified",
    "sample_property_match_verified",
    "reviewer_authenticated",
    "integration_authorized",
)


def evaluate_integration_policy(
    review_filename: str,
    verification: dict | None = None,
) -> dict:
    """
    Evaluate the proposed integration requirements.

    verification:
        Evidence supplied by a future trusted
        verification service.

    IMPORTANT:
        Boolean flags are not proof of verification.
        This function must not be used alone
        to authorize database writes.
    """

    reasons = []

    if verification is None:
        verification = {}

    if not isinstance(verification, dict):
        raise ValueError(
            "Verification information must be a dictionary."
        )

    _, review = load_review(review_filename)

    property_id = review.get("property_id")

    property_result = get_property(property_id)

    if property_result.get("status") != "success":
        reasons.append(
            "Target property does not exist."
        )

    if not check_source(review):
        reasons.append(
            "Original PDF is missing or its checksum differs."
        )

    report = review.get("report", {})

    if report.get("property_id") != property_id:
        reasons.append(
            "Report and review property identifiers differ."
        )

    validation = validate_soil_report_v13(report)

    if validation["status"] != "valid":
        reasons.append(
            "Soil report validation failed."
        )

    if validation["recorded_parameters"] == 0:
        reasons.append(
            "No soil measurements are available."
        )

    if not validation["metadata_complete"]:
        reasons.append(
            "Laboratory metadata is incomplete."
        )

    classification = review.get(
        "document_classification",
        "unknown",
    )

    if classification == "synthetic_test_report":
        reasons.append(
            "Synthetic reports cannot enter genuine "
            "laboratory data integration."
        )

    if classification != "genuine_lab_report":
        reasons.append(
            "Report is not classified as a genuine "
            "laboratory report candidate."
        )

    decision = review.get("review_decision")

    if (
        not isinstance(decision, dict)
        or decision.get("decision") != "approve"
        or review.get("ingestion_status") != "extraction_approved"
    ):
        reasons.append(
            "Approved human extraction review is missing."
        )

    missing_evidence = []

    for field in REQUIRED_VERIFICATION_FIELDS:

        if verification.get(field) is not True:
            missing_evidence.append(field)

    if missing_evidence:
        reasons.append(
            "Independent verification requirements "
            "have not been established: "
            + ", ".join(missing_evidence)
        )

    # Deliberate hard block:
    #
    # This local prototype has no trusted identity
    # provider or independent laboratory verification
    # service connected.
    #
    # Even manually supplied True flags cannot
    # authorize database integration.

    reasons.append(
        "Trusted verification and authenticated "
        "authorization services are not implemented."
    )

    return {
        "status": "blocked",
        "property_id": property_id,
        "review_file": Path(review_filename).name,
        "validation_status": validation["status"],
        "integration_allowed": False,
        "database_updated": False,
        "missing_verification": missing_evidence,
        "reasons": reasons,
    }