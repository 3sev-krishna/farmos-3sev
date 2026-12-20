"""
FarmOS V1.3 - Stage 7B
Firestore Transaction Demonstration

3SEV Ventures (OPC) Pvt. Ltd.

Purpose:
- Test atomic multi-document Firestore writes.
- Prevent duplicate demonstrations.
- Preserve an earlier property state.
- Create a transaction audit event.

SECURITY:
- Demonstration collections only.
- No genuine property updates.
- No laboratory verification.
- Not an ADK tool.
"""

import json
import sys

from google.cloud import firestore

from app.firestore_store import get_firestore_client


DEMO_PROPERTY_ID = "TXN-DEMO-001"
DEMO_REPORT_ID = "TXN-REPORT-001"
DEMO_APPROVAL_ID = "TXN-APPROVAL-001"
DEMO_EVENT_ID = "TXN-EVENT-001"

COLLECTIONS = {
    "properties": "farmos_txn_demo_properties",
    "reports": "farmos_txn_demo_reports",
    "approvals": "farmos_txn_demo_approvals",
    "audits": "farmos_txn_demo_audits",
}


def references(db):
    """Return references to isolated demonstration documents."""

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

        "audit": db.collection(
            COLLECTIONS["audits"]
        ).document(DEMO_EVENT_ID),
    }


def preview_transaction() -> dict:
    """Describe the demonstration without performing writes."""

    return {
        "status": "preview_only",
        "database": "farmos",
        "property_id": DEMO_PROPERTY_ID,
        "report_id": DEMO_REPORT_ID,
        "approval_id": DEMO_APPROVAL_ID,
        "audit_event_id": DEMO_EVENT_ID,
        "demonstration": True,
        "genuine_lab_report": False,
        "affects_pavan_celeste": False,
        "database_updated": False,
        "collections": COLLECTIONS,
    }


@firestore.transactional
def _create_demo_transaction(transaction, refs):
    """
    Execute atomic demo writes.

    Every document must be absent.

    All reads occur before any writes.
    """

    snapshots = {
        name: ref.get(transaction=transaction)
        for name, ref in refs.items()
    }

    existing = [
        name
        for name, snapshot in snapshots.items()
        if snapshot.exists
    ]

    if existing:
        return {
            "status": "blocked",
            "reason": "Demonstration documents already exist.",
            "existing_documents": existing,
            "database_updated": False,
        }

    property_data = {
        "property_id": DEMO_PROPERTY_ID,
        "demonstration": True,
        "active_soil_report_id": DEMO_REPORT_ID,
        "previous_soil_report_id": None,
        "laboratory_verified": False,
        "status": "transaction_demo_only",
    }

    report_data = {
        "report_id": DEMO_REPORT_ID,
        "property_id": DEMO_PROPERTY_ID,
        "demonstration": True,
        "document_classification": "synthetic_test_report",
        "laboratory_verified": False,
        "measurements": {},
        "status": "transaction_demo_only",
    }

    approval_data = {
        "approval_id": DEMO_APPROVAL_ID,
        "property_id": DEMO_PROPERTY_ID,
        "report_id": DEMO_REPORT_ID,
        "demonstration": True,
        "authorization_status": "synthetic_demo_only",
        "authenticated_reviewer": False,
    }

    audit_data = {
        "event_id": DEMO_EVENT_ID,
        "event_type": "transaction_demo_created",
        "property_id": DEMO_PROPERTY_ID,
        "report_id": DEMO_REPORT_ID,
        "previous_report_id": None,
        "new_report_id": DEMO_REPORT_ID,
        "demonstration": True,
    }

    # These four writes are committed atomically.
    transaction.create(refs["property"], property_data)
    transaction.create(refs["report"], report_data)
    transaction.create(refs["approval"], approval_data)
    transaction.create(refs["audit"], audit_data)

    return {
        "status": "transaction_prepared",
        "demonstration": True,
        "documents": 4,
    }


def run_demo_transaction() -> dict:
    """Execute the transaction against isolated collections."""

    db = get_firestore_client()
    refs = references(db)

    transaction = db.transaction()

    result = _create_demo_transaction(
        transaction,
        refs,
    )

    if result["status"] == "blocked":
        return result

    return {
        "status": "success",
        "message": "Isolated transaction committed.",
        "demonstration": True,
        "documents_created": 4,
        "property_id": DEMO_PROPERTY_ID,
    }


def verify_demo_transaction() -> dict:
    """Read all four documents and verify relationships."""

    db = get_firestore_client()
    refs = references(db)

    snapshots = {
        name: ref.get()
        for name, ref in refs.items()
    }

    if not all(
        snapshot.exists for snapshot in snapshots.values()
    ):
        return {
            "status": "failed",
            "message": "One or more demonstration documents are missing.",
        }

    documents = {
        name: snapshot.to_dict()
        for name, snapshot in snapshots.items()
    }

    property_data = documents["property"]
    report_data = documents["report"]
    approval_data = documents["approval"]
    audit_data = documents["audit"]

    checks = {
        "property_report_reference": (
            property_data["active_soil_report_id"]
            == DEMO_REPORT_ID
        ),

        "report_property_reference": (
            report_data["property_id"]
            == DEMO_PROPERTY_ID
        ),

        "approval_report_reference": (
            approval_data["report_id"]
            == DEMO_REPORT_ID
        ),

        "audit_report_reference": (
            audit_data["new_report_id"]
            == DEMO_REPORT_ID
        ),

        "synthetic_not_verified": (
            report_data["laboratory_verified"] is False
        ),

        "no_genuine_approval": (
            approval_data["authenticated_reviewer"] is False
        ),

        "demonstration_only": all(
            doc.get("demonstration") is True
            for doc in documents.values()
        ),
    }

    return {
        "status": (
            "success" if all(checks.values()) else "failed"
        ),
        "checks": checks,
        "documents_verified": len(documents),
    }


def main():
    if len(sys.argv) != 2:
        raise SystemExit(
            "Usage: python -m app.firestore_soil_transaction "
            "preview|run|verify"
        )

    command = sys.argv[1]

    if command == "preview":
        result = preview_transaction()

    elif command == "run":
        result = run_demo_transaction()

    elif command == "verify":
        result = verify_demo_transaction()

    else:
        raise SystemExit("Unknown command.")

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()