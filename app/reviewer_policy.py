"""
FarmOS V1.3
Reviewer Authorization Policy

Authorization decisions require an authenticated
identity supplied by a trusted backend.
"""

ROLE_PERMISSIONS = {
    "landowner": {
        "property:read",
    },

    "farm_operator": {
        "property:read",
        "soil:submit",
    },

    "soil_reviewer": {
        "property:read",
        "soil:read",
        "soil:review",
    },

    "soil_approver": {
        "property:read",
        "soil:read",
        "soil:approve",
    },

    "platform_admin": {
        "property:read",
        "access:manage",
    },

    "agent_service": {
        "property:read",
        "soil:read",
    },
}


def authorize_action(
    verified_identity: dict,
    action: str,
    property_id: str,
) -> dict:
    """
    Evaluate application authorization.

    verified_identity must come from trusted
    server-side token verification.

    This function does not authenticate users.
    """

    if not isinstance(verified_identity, dict):
        return {
            "allowed": False,
            "reason": "Missing authenticated identity.",
        }

    user_id = verified_identity.get("uid")
    role = verified_identity.get("role")
    allowed_properties = verified_identity.get(
        "property_ids", []
    )

    if not user_id:
        return {
            "allowed": False,
            "reason": "Missing authenticated user ID.",
        }

    permissions = ROLE_PERMISSIONS.get(role, set())

    if action not in permissions:
        return {
            "allowed": False,
            "reason": "Role does not permit this action.",
        }

    if property_id not in allowed_properties:
        return {
            "allowed": False,
            "reason": "Property access denied.",
        }

    return {
        "allowed": True,
        "user_id": user_id,
        "role": role,
        "action": action,
        "property_id": property_id,
    }