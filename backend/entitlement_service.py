"""
entitlement_service.py
======================
Mocks a real entitlement REST API call.
When your org's real entitlement server is ready,
replace the MOCK_USERS dict + _call_real_api() with the actual HTTP call.
Nothing else in the project needs to change.
"""

import requests

# ---------------------------------------------------------------------------
# Mock entitlement data — replace with real API call later
# ---------------------------------------------------------------------------
MOCK_USERS = {
    "alice@bank.com":  {"name": "Alice",  "has_access": True,  "role": "Trader"},
    "bob@bank.com":    {"name": "Bob",    "has_access": True,  "role": "Analyst"},
    "carol@bank.com":  {"name": "Carol",  "has_access": True,  "role": "Manager"},
    "dave@bank.com":   {"name": "Dave",   "has_access": False, "role": "Intern"},
    "eve@bank.com":    {"name": "Eve",    "has_access": True,  "role": "Trader"},
    "frank@bank.com":  {"name": "Frank",  "has_access": False, "role": "Support"},
    "grace@bank.com":  {"name": "Grace",  "has_access": True,  "role": "Analyst"},
    "henry@bank.com":  {"name": "Henry",  "has_access": True,  "role": "Trader"},
    "irene@bank.com":  {"name": "Irene",  "has_access": False, "role": "HR"},
    "john@bank.com":   {"name": "John",   "has_access": True,  "role": "Manager"},
}


def check_entitlement(email: str) -> dict:
    """
    Check if a user has access to Trade Investigator.

    Currently mocks the entitlement REST API call.
    When real API is ready, swap the mock block below with:
        return _call_real_api(email)

    Returns:
        {
          "found":      True/False,
          "has_access": True/False,
          "name":       "Alice",
          "role":       "Trader",
          "message":    "human readable result"
        }
    """

    # ── MOCK: simulates calling GET /entitlements?email=... ─────────────────
    email = email.lower().strip()
    user  = MOCK_USERS.get(email)

    if not user:
        return {
            "found":      False,
            "has_access": False,
            "name":       None,
            "role":       None,
            "message":    f"User {email} not found in entitlement system."
        }

    return {
        "found":      True,
        "has_access": user["has_access"],
        "name":       user["name"],
        "role":       user["role"],
        "message": (
            f"{user['name']} ({user['role']}) has trade access."
            if user["has_access"]
            else f"{user['name']} ({user['role']}) does not have trade access."
        )
    }

    # ── REAL API (uncomment when ready) ─────────────────────────────────────
    # return _call_real_api(email)


def _call_real_api(email: str) -> dict:
    """
    Real entitlement REST API call — plug in your org's endpoint here.
    """
    try:
        resp = requests.get(
            url="https://your-org-entitlement-server/api/entitlements",
            params={"email": email},
            headers={"Authorization": "Bearer YOUR_TOKEN"},
            timeout=10,
            verify=False  # set True in production
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "found":      True,
            "has_access": data.get("hasTradeAccess", False),
            "name":       data.get("name", email),
            "role":       data.get("role", "Unknown"),
            "message":    data.get("message", "")
        }
    except Exception as e:
        return {
            "found":      False,
            "has_access": False,
            "name":       None,
            "role":       None,
            "message":    f"Entitlement API error: {str(e)}"
        }
