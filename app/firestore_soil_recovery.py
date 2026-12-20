"""
FarmOS V1.3 - Stage 7C
Transactional Recovery and Audit Validation

3SEV Ventures (OPC) Pvt. Ltd.

SAFETY:
- Operates only on isolated demonstration collections.
- Never modifies the genuine properties collection.
- Never treats synthetic documents as laboratory evidence.
- Preserves original report and approval documents.
- Records a new recovery audit event.
- Prevents duplicate recovery.

Not intended for production authorization.
"""

import json
import sys

from datetime import datetime, timezone

from google.cloud import firestore

from app.firestore_store import get_firestore_client

from app.firestore_soil_transaction import (
    DEMO_PROPERTY_ID,
    DEMO_REPORT_ID,
    DEMO_APPROVAL_ID,
    DEMO_EVENT_ID,
    COLLECTIONS,
)


RECOVERY_EVENT_ID = "TXN-RECOVERY-001"


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def get_references(db):
    """Get isolated demonstration document references."""

    return {
        "property": db.collection(
            COLLECTIONS["properties"]
        ).document(DEMO_PROPERTY_ID),

        "report": db.collection(
            COLLECTIONS["reports"]
        ).document(DEMO_REPORT_ID),

        "approval": db.collection(
            COLLECTIONS["approvals"]
        ).document(DEMO_APPROVAL_ID),

        "original_audit": db.collection(
            COLLECTIONS["audits"]
        ).document(DEMO_EVENT_ID),

        "recovery_audit": db.collection(
            COLLECTIONS["audits"]
        ).document(RECOVERY_EVENT_ID),
    }


def preview_recovery():
    """Describe the planned recovery without writing data."""

    return {
        "status": "preview_only",
        "property_id": DEMO_PROPERTY_ID,
        "current_report_id": DEMO_REPORT_ID,
        "restore_report_id": None,
        "recovery_event_id": RECOVERY_EVENT_ID,
        "demonstration": True,
        "database_updated": False,
        "affects_pavan_celeste": False,
    }


@firestore.transactional
def _recover_transaction(transaction, refs):
    """
    Execute the recovery atomically.

    All reads occur before writes.
    """

    snapshots = {
        name: reference.get(transaction=transaction)
        for name, reference in refs.items()
    }

    required = (
        "property",
        "report",
        "approval",
        "original_audit",
    )

    missing = [
        name
        for name in required
        if not snapshots[name].exists
    ]

    if missing:
        return {
            "status": "blocked",
            "reason": "Required demonstration records missing.",
            "missing": missing,
        }

    if snapshots["recovery_audit"].exists:
        return {
            "status": "blocked",
            "reason": "Recovery was already recorded.",
        }

    property_data = snapshots["property"].to_dict()
    report_data = snapshots["report"].to_dict()
    approval_data = snapshots["approval"].to_dict()
    original_audit = snapshots["original_audit"].to_dict()

    documents = (
        property_data,
        report_data,
        approval_data,
        original_audit,
    )

    if not all(
        document.get("demonstration") is True
        for document in documents
    ):
        return {
            "status": "blocked",
            "reason": "Non-demonstration document detected.",
        }

    if property_data.get("property_id") != DEMO_PROPERTY_ID:
        return {
            "status": "blocked",
            "reason": "Property ID mismatch.",
        }

    if property_data.get(
        "active_soil_report_id"
    ) != DEMO_REPORT_ID:
        return {
            "status": "blocked",
            "reason": "Active report does not match expected report.",
        }

    if property_data.get("previous_soil_report_id") is not None:
        return {
            "status": "blocked",
            "reason": "Unexpected previous report reference.",
        }

    if report_data.get("report_id") != DEMO_REPORT_ID:
        return {
            "status": "blocked",
            "reason": "Report identity mismatch.",
        }

    if report_data.get("property_id") != DEMO_PROPERTY_ID:
        return {
            "status": "blocked",
            "reason": "Report property mismatch.",
        }

    if report_data.get(
        "document_classification"
    ) != "synthetic_test_report":
        return {
            "status": "blocked",
            "reason": "Expected synthetic demonstration report.",
        }

    if report_data.get("laboratory_verified") is not False:
        return {
            "status": "blocked",
            "reason": "Unexpected laboratory verification status.",
        }

    if approval_data.get("approval_id") != DEMO_APPROVAL_ID:
        return {
            "status": "blocked",
            "reason": "Approval identity mismatch.",
        }

    if approval_data.get("report_id") != DEMO_REPORT_ID:
        return {
            "status": "blocked",
            "reason": "Approval report mismatch.",
        }

    if approval_data.get("property_id") != DEMO_PROPERTY_ID:
        return {
            "status": "blocked",
            "reason": "Approval property mismatch.",
        }

    if approval_data.get("authenticated_reviewer") is not False:
        return {
            "status": "blocked",
            "reason": "Unexpected reviewer authentication state.",
        }

    if original_audit.get("event_id") != DEMO_EVENT_ID:
        return {
            "status": "blocked",
            "reason": "Original audit identity mismatch.",
        }

    if original_audit.get("new_report_id") != DEMO_REPORT_ID:
        return {
            "status": "blocked",
            "reason": "Original audit report mismatch.",
        }

    # Restore the previous reference.
    transaction.update(
        refs["property"],
        {
            "active_soil_report_id": None,
            "previous_soil_report_id": None,
            "recovery_status": "recovered_demo",
        },
    )

    # Preserve report content.
    # Only update its demonstration state.
    transaction.update(
        refs["report"],
        {
            "status": "recovered_demo",
            "laboratory_verified": False,
        },
    )

    recovery_audit = {
        "event_id": RECOVERY_EVENT_ID,
        "event_type": "soil_report_recovery_demo",
        "property_id": DEMO_PROPERTY_ID,
        "report_id": DEMO_REPORT_ID,
        "previous_report_id": DEMO_REPORT_ID,
        "new_report_id": None,
        "original_event_id": DEMO_EVENT_ID,
        "demonstration": True,
        "authenticated_reviewer": False,
        "authorization_status": "demo_only",
        "timestamp_utc": utc_now(),
    }

    transaction.create(
        refs["recovery_audit"],
        recovery_audit,
    )

    return {
        "status": "recovery_prepared",
        "property_id": DEMO_PROPERTY_ID,
    }


def run_recovery():
    """Run the isolated recovery transaction."""

    db = get_firestore_client()
    refs = get_references(db)

    transaction = db.transaction()

    result = _recover_transaction(
        transaction,
        refs,
    )

    if result["status"] == "blocked":
        return result

    return {
        "status": "success",
        "property_id": DEMO_PROPERTY_ID,
        "message": "Demonstration recovery committed.",
        "database_updated": True,
        "demonstration": True,
    }


def verify_recovery():
    """Verify the recovery and audit history."""

    db = get_firestore_client()
    refs = get_references(db)

    snapshots = {
        name: reference.get()
        for name, reference in refs.items()
    }

    if not all(
        snapshot.exists for snapshot in snapshots.values()
    ):
        return {
            "status": "failed",
            "message": "Recovery records are missing.",
        }

    property_data = snapshots["property"].to_dict()
    report_data = snapshots["report"].to_dict()
    approval_data = snapshots["approval"].to_dict()
    original_audit = snapshots["original_audit"].to_dict()
    recovery_audit = snapshots["recovery_audit"].to_dict()

    checks = {
        "active_reference_restored": (
            property_data.get("active_soil_report_id") is None
        ),

        "previous_reference_restored": (
            property_data.get("previous_soil_report_id") is None
        ),

        "report_preserved": (
            report_data.get("report_id") == DEMO_REPORT_ID
        ),

        "report_marked_recovered": (
            report_data.get("status") == "recovered_demo"
        ),

        "report_remains_unverified": (
            report_data.get("laboratory_verified") is False
        ),

        "approval_preserved": (
            approval_data.get("approval_id") == DEMO_APPROVAL_ID
        ),

        "original_audit_preserved": (
            original_audit.get("event_id") == DEMO_EVENT_ID
        ),

        "recovery_audit_created": (
            recovery_audit.get("event_id") == RECOVERY_EVENT_ID
        ),

        "correct_audit_lineage": (
            recovery_audit.get("original_event_id")
            == DEMO_EVENT_ID
        ),

        "demonstration_only": (
            recovery_audit.get("demonstration") is True
        ),
    }

    return {
        "status": (
            "success" if all(checks.values()) else "failed"
        ),
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "total_checks": len(checks),
    }


def main():

    if len(sys.argv) != 2:
        raise SystemExit(
            "Usage: python -m app.firestore_soil_recovery "
            "preview|run|verify"
        )

    action = sys.argv[1]

    if action == "preview":
        result = preview_recovery()

    elif action == "run":
        result = run_recovery()

    elif action == "verify":
        result = verify_recovery()

    else:
        raise SystemExit("Unknown action.")

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()