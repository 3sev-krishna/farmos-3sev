"""
FarmOS V1.3 - Stage 7A
Firestore Soil Report Schema

3SEV Ventures (OPC) Pvt. Ltd.

Defines the structures for:

1. Soil laboratory reports
2. Soil approval records
3. Soil audit events

No Firestore writes.
No laboratory measurements are invented.
"""

import re

from datetime import datetime, timezone

from app.soil_intelligence import SOIL_PARAMETERS


SCHEMA_VERSION = "1.3"

COLLECTIONS = {
    "properties": "properties",
    "soil_reports": "soil_reports",
    "soil_approvals": "soil_approvals",
    "soil_audit_events": "soil_audit_events",
}


def utc_now():
    """Return the current UTC timestamp."""

    return datetime.now(timezone.utc).isoformat()


def valid_identifier(value):
    """Allow safe, nonempty Firestore document identifiers."""

    return (
        isinstance(value, str)
        and re.fullmatch(
            r"[A-Za-z0-9_-]{1,100}",
            value
        ) is not None
    )


def create_measurement_schema():
    """
    Create an empty measurement structure.

    Unknown values remain None.
    """

    measurements = {}

    for parameter in SOIL_PARAMETERS:

        measurements[parameter] = {
            "value": None,
            "unit": None,
            "chemical_form": None,
            "test_method": None,
            "source_text": None,
            "verified": False,
        }

    return measurements


def create_soil_report_schema(
    report_id: str,
    property_id: str,
):
    """
    Create an empty soil report record.
    """

    if not valid_identifier(report_id):
        raise ValueError("Invalid report ID.")

    if not valid_identifier(property_id):
        raise ValueError("Invalid property ID.")

    return {

        "schema_version": SCHEMA_VERSION,

        "report_id": report_id,

        "property_id": property_id,

        "document_type": "soil_laboratory_report",

        "document_classification": "unknown",

        "laboratory": {
            "name": None,
            "report_reference": None,
            "report_date": None,
            "sample_id": None,
        },

        "source_document": {
            "storage_uri": None,
            "sha256": None,
        },

        "sampling": {
            "sample_date": None,
            "sample_depth_cm": None,
            "sample_location": None,
            "property_match_verified": False,
        },

        "measurements": create_measurement_schema(),

        "validation": {
            "status": "not_validated",
            "errors": [],
            "warnings": [],
        },

        "review": {
            "status": "awaiting_review",
            "reviewer_uid": None,
            "reviewed_at": None,
        },

        "verification": {
            "laboratory_identity_verified": False,
            "report_authenticity_verified": False,
            "sample_property_match_verified": False,
            "laboratory_verified": False,
        },

        "integration": {
            "status": "not_integrated",
            "approval_id": None,
            "integrated_at": None,
        },

        "created_at": utc_now(),
    }


def create_approval_schema(
    approval_id: str,
    report_id: str,
    property_id: str,
):
    """
    Create an unsigned approval record.

    This is not an authenticated approval.
    """

    for identifier in (
        approval_id,
        report_id,
        property_id,
    ):
        if not valid_identifier(identifier):
            raise ValueError("Invalid approval identifier.")

    return {

        "schema_version": SCHEMA_VERSION,

        "approval_id": approval_id,

        "report_id": report_id,

        "property_id": property_id,

        "status": "pending",

        "reviewer_uid": None,

        "approver_uid": None,

        "reviewed_at": None,

        "approved_at": None,

        "authorization_reference": None,

        "evidence_verified": False,

        "created_at": utc_now(),
    }


def create_audit_event_schema(
    event_id: str,
    property_id: str,
    report_id: str,
):
    """
    Create an uncommitted audit-event structure.
    """

    for identifier in (
        event_id,
        property_id,
        report_id,
    ):
        if not valid_identifier(identifier):
            raise ValueError("Invalid audit identifier.")

    return {

        "schema_version": SCHEMA_VERSION,

        "event_id": event_id,

        "property_id": property_id,

        "report_id": report_id,

        "event_type": "not_assigned",

        "previous_report_id": None,

        "new_report_id": None,

        "actor_uid": None,

        "authorization_reference": None,

        "timestamp_utc": utc_now(),

        "details": {},
    }


def validate_schema_relationships(
    report: dict,
    approval: dict,
    audit: dict,
):
    """
    Validate references between three record structures.

    Checks document identity consistency only.
    Does not verify authenticity or authorize writes.
    """

    errors = []

    for name, document in (
        ("report", report),
        ("approval", approval),
        ("audit", audit),
    ):
        if not isinstance(document, dict):
            return {
                "status": "invalid",
                "errors": [f"{name} must be a dictionary."],
            }

    property_ids = {
        report.get("property_id"),
        approval.get("property_id"),
        audit.get("property_id"),
    }

    report_ids = {
        report.get("report_id"),
        approval.get("report_id"),
        audit.get("report_id"),
    }

    if len(property_ids) != 1:
        errors.append(
            "Property identifiers do not match."
        )

    if len(report_ids) != 1:
        errors.append(
            "Report identifiers do not match."
        )

    if not valid_identifier(report.get("property_id")):
        errors.append("Invalid property identifier.")

    if not valid_identifier(report.get("report_id")):
        errors.append("Invalid report identifier.")

    if len(report.get("measurements", {})) != len(
        SOIL_PARAMETERS
    ):
        errors.append(
            "Soil report must contain all 12 parameter structures."
        )

    return {
        "status": "valid" if not errors else "invalid",
        "errors": errors,
        "property_id": report.get("property_id"),
        "report_id": report.get("report_id"),
    }