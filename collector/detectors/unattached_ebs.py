from .base import finding
import pricing

RESOURCE_TYPE = "EBS"


def detect(account_id, session, region, cfg):
    ec2 = session.client("ec2", region_name=region)
    out = []
    paginator = ec2.get_paginator("describe_volumes")
    for page in paginator.paginate(Filters=[{"Name": "status", "Values": ["available"]}]):
        for vol in page["Volumes"]:
            size = vol.get("Size", 0)
            out.append(finding(
                account_id, region, RESOURCE_TYPE, vol["VolumeId"],
                reason="unattached (status=available)",
                savings=pricing.ebs_monthly(size),
                details=f"size={size}GB; type={vol.get('VolumeType', '')}; created={vol.get('CreateTime', '')}",
            ))
    return out
