"""
FarmOS V1.3 - Soil Human Review Workflow
3SEV Ventures (OPC) Pvt. Ltd.

Local single-operator review prototype.

Features:
- Display extracted soil measurements
- Validate corrected measurements
- Maintain review history
- Reject invalid measurements
- Prevent synthetic documents from receiving genuine approval
- Allow synthetic test reviews
- Preserve laboratory verification status

No property database modifications.
"""

import hashlib
import json
import os
import sys
import tempfile

from datetime import datetime, timezone
from pathlib import Path

from app.soil_validator import validate_soil_report_v13


# --------------------------------------------------
# DIRECTORY CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

REVIEW_DIR = BASE_DIR / "local_data" / "review"

INCOMING_DIR = BASE_DIR / "local_data" / "incoming"


# --------------------------------------------------
# UTILITY FUNCTIONS
# --------------------------------------------------

def utc_now():
    """Return the current UTC timestamp."""

    return datetime.now(timezone.utc).isoformat()


def load_review(filename: str):
    """Load an existing V2 soil review document."""

    if Path(filename).name != filename:
        raise ValueError(
            "Filename only; paths are not allowed."
        )

    if not filename.endswith("_review_v2.json"):
        raise ValueError(
            "Expected a V2 review JSON filename."
        )

    path = REVIEW_DIR / filename

    if not path.is_file():
        raise FileNotFoundError(
            f"Review file not found: {filename}"
        )

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return path, data


def save_review(path: Path, data: dict):
    """
    Save review data through a temporary file.

    This reduces the risk of partial file writes.
    """

    REVIEW_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_path = None

    try:

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=REVIEW_DIR,
            suffix=".tmp",
            delete=False,
        ) as temp:

            json.dump(
                data,
                temp,
                indent=2,
                ensure_ascii=False
            )

            temp_path = Path(temp.name)

        os.replace(temp_path, path)

    finally:

        if temp_path and temp_path.exists():
            temp_path.unlink()


def add_audit(
    data,
    action,
    reviewer,
    details
):
    """Record a local review action."""

    data.setdefault(
        "review_history",
        []
    ).append({

        "timestamp_utc": utc_now(),

        "action": action,

        "reviewer": reviewer,

        "details": details,

    })


def check_source(data):
    """
    Verify that the original PDF matches
    the stored SHA-256 fingerprint.
    """

    filename = data.get("source_file", "")

    if not isinstance(filename, str) or not filename:
        return False

    if Path(filename).name != filename:
        return False

    source = INCOMING_DIR / filename

    if not source.is_file():
        return False

    actual_hash = hashlib.sha256(
        source.read_bytes()
    ).hexdigest()

    return (
        actual_hash == data.get("source_sha256")
    )


# --------------------------------------------------
# DISPLAY SOIL REVIEW
# --------------------------------------------------

def read_report(filename: str):
    """Display soil measurements and validation results."""

    _, data = load_review(filename)

    measurements = data["report"]["measurements"]

    print("\n=====================================")
    print("       FarmOS Soil Report Review")
    print("=====================================")

    print("Property:", data["property_id"])

    print("Document:", data["source_file"])

    print(
        "Classification:",
        data.get(
            "document_classification",
            "unknown"
        )
    )

    print(
        "Review Status:",
        data.get("ingestion_status")
    )

    print(
        "Original PDF Matches:",
        check_source(data)
    )

    print("\n-------------------------------------")
    print("SOIL MEASUREMENTS")
    print("-------------------------------------")

    for parameter, measurement in measurements.items():

        print(
            f"{parameter}: "
            f"{measurement.get('value')} "
            f"{measurement.get('unit') or ''}"
        )

    result = validate_soil_report_v13(
        data["report"]
    )

    print("\n-------------------------------------")
    print("VALIDATION RESULTS")
    print("-------------------------------------")

    print("Status:", result["status"])

    print(
        "Recorded Parameters:",
        result["recorded_parameters"]
    )

    print(
        "Completeness:",
        result["completeness_percentage"],
        "%"
    )

    print(
        "Metadata Complete:",
        result["metadata_complete"]
    )

    print(
        "Errors:",
        result["errors"]
    )

    print(
        "Warnings:",
        result["warnings"]
    )

    print("\n-------------------------------------")


# --------------------------------------------------
# CONTROLLED MEASUREMENT CORRECTION
# --------------------------------------------------

def correct_measurement(
    filename: str,
    parameter: str,
    value: str,
    unit: str,
    reviewer: str,
):
    """
    Correct an extracted measurement.

    Corrections require validation before saving.
    """

    path, data = load_review(filename)

    if data.get("review_decision") is not None:
        raise ValueError(
            "A finalized review cannot be edited."
        )

    if not check_source(data):
        raise ValueError(
            "Original PDF missing or changed."
        )

    measurements = data["report"]["measurements"]

    if parameter not in measurements:
        raise ValueError(
            "Unknown soil parameter."
        )

    previous = dict(
        measurements[parameter]
    )

    try:

        numeric_value = float(value)

    except (ValueError, TypeError):

        raise ValueError(
            "Measurement must be numeric."
        )

    cleaned_unit = unit.strip() if unit else None

    # Update the in-memory review only.
    measurements[parameter].update({

        "value": numeric_value,

        "unit": cleaned_unit,

        "source": "human_corrected_extraction",

        "verified": False,

    })

    # Run the complete soil validator.
    result = validate_soil_report_v13(
        data["report"]
    )

    if result["status"] != "valid":

        raise ValueError(
            "Correction rejected: "
            + "; ".join(result["errors"])
        )

    data["validation"] = result

    data["ingestion_status"] = (
        "review_in_progress"
    )

    add_audit(
        data,
        "measurement_corrected",
        reviewer,
        {
            "parameter": parameter,
            "previous": previous,
            "new_value": numeric_value,
            "new_unit": cleaned_unit,
        }
    )

    save_review(path, data)

    return {

        "status": "correction_saved",

        "parameter": parameter,

        "value": numeric_value,

        "unit": cleaned_unit,

    }


# --------------------------------------------------
# HUMAN REVIEW FINALIZATION
# --------------------------------------------------

def finalize_review(
    filename: str,
    decision: str,
    reviewer: str,
):
    """
    Finalize a human review.

    Decisions:
        approve - accept extraction from a genuine
                  laboratory-report candidate
        reject  - reject the report
        test    - complete synthetic test review

    Extraction approval never establishes
    laboratory authenticity.
    """

    path, data = load_review(filename)

    # ----------------------------------------------
    # 1. PREVENT REPEATED FINALIZATION
    # ----------------------------------------------

    if data.get("review_decision") is not None:

        raise ValueError(
            "Review already finalized."
        )

    # ----------------------------------------------
    # 2. VERIFY SOURCE FILE
    # ----------------------------------------------

    if not check_source(data):

        raise ValueError(
            "Original PDF missing or changed."
        )

    # ----------------------------------------------
    # 3. VALIDATE REVIEW DECISION
    # ----------------------------------------------

    if decision not in (
        "approve",
        "reject",
        "test"
    ):

        raise ValueError(
            "Invalid review decision."
        )

    # ----------------------------------------------
    # 4. CHECK DOCUMENT CLASSIFICATION FIRST
    # ----------------------------------------------

    classification = data.get(
        "document_classification",
        "unknown"
    )

    # IMPORTANT FIX:
    # Block synthetic reports before evaluating
    # laboratory metadata completeness.

    if decision == "approve":

        if classification != "genuine_lab_report":

            raise ValueError(
                "Only genuine laboratory report candidates "
                "can enter extraction approval."
            )

    if decision == "test":

        if classification != "synthetic_test_report":

            raise ValueError(
                "Test review is reserved for synthetic documents."
            )

    # ----------------------------------------------
    # 5. VALIDATE REPORT CONTENT
    # ----------------------------------------------

    result = validate_soil_report_v13(
        data["report"]
    )

    if decision != "reject":

        if result["status"] != "valid":

            raise ValueError(
                "Validation errors require "
                "rejection or correction."
            )

        if result["recorded_parameters"] == 0:

            raise ValueError(
                "No soil measurements recorded."
            )

        # Genuine extraction approval requires
        # complete laboratory report metadata.
        #
        # Synthetic test review does not require
        # complete laboratory metadata.

        if decision == "approve":

            if not result["metadata_complete"]:

                raise ValueError(
                    "Report metadata is incomplete."
                )

    # ----------------------------------------------
    # 6. SET FINAL REVIEW STATUS
    # ----------------------------------------------

    if decision == "approve":

        status = "extraction_approved"

    elif decision == "test":

        status = "test_reviewed"

    else:

        status = "rejected"

    # ----------------------------------------------
    # 7. RECORD FINAL DECISION
    # ----------------------------------------------

    data["validation"] = result

    data["ingestion_status"] = status

    data["review_decision"] = {

        "decision": decision,

        "reviewer": reviewer,

        "timestamp_utc": utc_now(),

    }

    # Human extraction review does not mean
    # laboratory verification.

    data["validation"][
        "laboratory_verified"
    ] = False

    # ----------------------------------------------
    # 8. RECORD AUDIT HISTORY
    # ----------------------------------------------

    add_audit(
        data,
        "review_finalized",
        reviewer,
        {
            "decision": decision,
            "status": status,
        },
    )

    # ----------------------------------------------
    # 9. SAVE REVIEW
    # ----------------------------------------------

    save_review(path, data)

    return {

        "status": status,

        "property_id": data["property_id"],

        "reviewer": reviewer,

        "laboratory_verified": False,

    }


# --------------------------------------------------
# COMMAND-LINE INTERFACE
# --------------------------------------------------

if __name__ == "__main__":

    if len(sys.argv) < 3:

        raise SystemExit(
            "Usage: python -m app.soil_review "
            "show|correct|finalize FILE [args]"
        )

    action = sys.argv[1]

    filename = sys.argv[2]

    # ----------------------------------------------
    # DISPLAY REVIEW
    # ----------------------------------------------

    if action == "show" and len(sys.argv) == 3:

        read_report(filename)

    # ----------------------------------------------
    # CORRECT MEASUREMENT
    # ----------------------------------------------

    elif action == "correct" and len(sys.argv) == 7:

        result = correct_measurement(
            filename,
            sys.argv[3],
            sys.argv[4],
            sys.argv[5],
            sys.argv[6],
        )

        print(
            json.dumps(
                result,
                indent=2
            )
        )

    # ----------------------------------------------
    # FINALIZE REVIEW
    # ----------------------------------------------

    elif action == "finalize" and len(sys.argv) == 5:

        result = finalize_review(
            filename,
            sys.argv[3],
            sys.argv[4],
        )

        print(
            json.dumps(
                result,
                indent=2
            )
        )

    else:

        raise SystemExit(
            "Invalid command arguments."
        )