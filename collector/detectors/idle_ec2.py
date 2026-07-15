from .base import finding
from metrics import average_metric
import pricing

RESOURCE_TYPE = "EC2"


def detect(account_id, session, region, cfg):
    ec2 = session.client("ec2", region_name=region)
    threshold = cfg.get("ec2_cpu_threshold", 5.0)
    days = cfg.get("lookback_days", 14)

    out = []
    paginator = ec2.get_paginator("describe_instances")
    for page in paginator.paginate(Filters=[{"Name": "instance-state-name", "Values": ["running"]}]):
        for res in page["Reservations"]:
            for inst in res["Instances"]:
                iid = inst["InstanceId"]
                cpu = average_metric(
                    session, region, "AWS/EC2", "CPUUtilization",
                    [{"Name": "InstanceId", "Value": iid}], days,
                )
                if cpu is None or cpu >= threshold:
                    continue
                itype = inst.get("InstanceType", "")
                out.append(finding(
                    account_id, region, RESOURCE_TYPE, iid,
                    reason=f"Avg CPU {cpu:.1f}% < {threshold}% over {days}d",
                    savings=pricing.ec2_monthly(itype),
                    details=f"type={itype}; name={_name(inst)}",
                ))
    return out


def _name(inst):
    for t in inst.get("Tags", []):
        if t.get("Key") == "Name":
            return t.get("Value", "")
    return ""
