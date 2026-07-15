from datetime import datetime, timezone, timedelta

from .base import finding
import pricing

RESOURCE_TYPE = "Snapshot"


def detect(account_id, session, region, cfg):
    ec2 = session.client("ec2", region_name=region)
    days_old = cfg.get("snapshot_max_age_days", 90)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days_old)

    out = []
    paginator = ec2.get_paginator("describe_snapshots")
    for page in paginator.paginate(OwnerIds=["self"]):
        for snap in page["Snapshots"]:
            start = snap.get("StartTime")
            if not start or start >= cutoff:
                continue
            size = snap.get("VolumeSize", 0)
            age = (datetime.now(timezone.utc) - start).days
            out.append(finding(
                account_id, region, RESOURCE_TYPE, snap["SnapshotId"],
                reason=f"{age}d old (> {days_old}d)",
                savings=pricing.snapshot_monthly(size),
                details=f"size={size}GB; volume={snap.get('VolumeId', '')}; desc={snap.get('Description', '')[:60]}",
            ))
    return out
