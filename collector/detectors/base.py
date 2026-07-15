# Finding dict lives here (not in __init__) so detectors can import it without
# a circular import against the package registry.


def finding(account_id, region, resource_type, resource_id, reason, savings, details=""):
    return {
        "account_id": account_id,
        "region": region,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "reason": reason,
        "estimated_monthly_savings": round(float(savings), 2),
        "details": details,
    }
