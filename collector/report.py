import csv
import io
from datetime import datetime

import boto3

FIELDNAMES = [
    "account_id", "region", "resource_type", "resource_id",
    "reason", "estimated_monthly_savings", "details",
]


def to_csv(findings):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDNAMES, extrasaction="ignore")
    writer.writeheader()
    for row in sorted(findings, key=lambda f: f["estimated_monthly_savings"], reverse=True):
        writer.writerow(row)
    return buf.getvalue()


def upload_csv(csv_text, bucket, prefix="cost-reports/", region="us-east-1"):
    ts = datetime.utcnow().strftime("%Y-%m-%d_%H-%M-%S")
    key = f"{prefix}cost_optimization_{ts}.csv"
    boto3.client("s3", region_name=region).put_object(
        Bucket=bucket, Key=key, Body=csv_text.encode("utf-8")
    )
    uri = f"s3://{bucket}/{key}"
    print(f"uploaded {uri}")
    return uri


def summarize(findings):
    total = round(sum(f["estimated_monthly_savings"] for f in findings), 2)
    by_type = {}
    for f in findings:
        agg = by_type.setdefault(f["resource_type"], {"count": 0, "savings": 0.0})
        agg["count"] += 1
        agg["savings"] = round(agg["savings"] + f["estimated_monthly_savings"], 2)
    return {"total_monthly_savings": total, "count": len(findings), "by_type": by_type}
