from .base import finding
import pricing

RESOURCE_TYPE = "EIP"


def detect(account_id, session, region, cfg):
    ec2 = session.client("ec2", region_name=region)
    out = []
    for addr in ec2.describe_addresses().get("Addresses", []):
        if addr.get("AssociationId") or addr.get("InstanceId") or addr.get("NetworkInterfaceId"):
            continue
        out.append(finding(
            account_id, region, RESOURCE_TYPE,
            addr.get("AllocationId", addr.get("PublicIp", "")),
            reason="allocated but not associated",
            savings=pricing.eip_monthly(),
            details=f"public_ip={addr.get('PublicIp', '')}; domain={addr.get('Domain', '')}",
        ))
    return out
