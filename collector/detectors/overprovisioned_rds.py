from .base import finding
from metrics import average_metric
import pricing

RESOURCE_TYPE = "RDS"


def detect(account_id, session, region, cfg):
    rds = session.client("rds", region_name=region)
    cpu_max = cfg.get("rds_cpu_threshold", 20.0)
    conn_max = cfg.get("rds_connection_threshold", 1.0)
    days = cfg.get("lookback_days", 14)

    out = []
    paginator = rds.get_paginator("describe_db_instances")
    for page in paginator.paginate():
        for db in page["DBInstances"]:
            if db.get("DBInstanceStatus") != "available":
                continue
            db_id = db["DBInstanceIdentifier"]
            dim = [{"Name": "DBInstanceIdentifier", "Value": db_id}]
            cpu = average_metric(session, region, "AWS/RDS", "CPUUtilization", dim, days)
            conn = average_metric(session, region, "AWS/RDS", "DatabaseConnections", dim, days)
            if cpu is None:
                continue
            if cpu >= cpu_max or (conn is not None and conn >= conn_max):
                continue
            db_class = db.get("DBInstanceClass", "")
            # assume a one-size downsize recovers about half the cost
            savings = round(pricing.rds_monthly(db_class) * 0.5, 2)
            conn_txt = f"{conn:.1f}" if conn is not None else "n/a"
            out.append(finding(
                account_id, region, RESOURCE_TYPE, db_id,
                reason=f"CPU {cpu:.1f}%, {conn_txt} conns over {days}d - downsize candidate",
                savings=savings,
                details=f"class={db_class}; engine={db.get('Engine', '')}; multi_az={db.get('MultiAZ', '')}",
            ))
    return out
