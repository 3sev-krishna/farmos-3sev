"""
FarmOS V1.3 - Firestore Property Storage
3SEV Ventures (OPC) Pvt. Ltd.

Google Cloud Project: farmos-3sev
Firestore Database: farmos

Initial implementation: READ ONLY.
"""

from google.cloud import firestore


PROJECT_ID = "farmos-3sev"
DATABASE_ID = "farmos"


def get_firestore_client():
    """Connect to the FarmOS Firestore database."""

    return firestore.Client(
        project=PROJECT_ID,
        database=DATABASE_ID,
    )


def get_cloud_property(property_id: str) -> dict:
    """Retrieve a property from Firestore."""

    db = get_firestore_client()

    document = (
        db.collection("properties")
        .document(property_id)
        .get()
    )

    if not document.exists:
        return {
            "status": "not_found",
            "property_id": property_id,
        }

    return {
        "status": "success",
        "property_id": property_id,
        "property": document.to_dict(),
    }