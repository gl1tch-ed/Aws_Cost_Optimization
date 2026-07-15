import os
from concurrent.futures import ThreadPoolExecutor, as_completed

import boto3

from aws_session import get_cross_account_session
from detectors import ALL_DETECTORS
import report
import ai_summary
import notify

ROLE_NAME = os.environ.get("MEMBER_ROLE_NAME", "CostOptimizerScanRole")
REGIONS = [r for r in os.environ.get("REGIONS", "us-east-1").split(",") if r]
REPORT_BUCKET = os.environ.get("REPORT_BUCKET")
MAX_WORKERS = int(os.environ.get("MAX_WORKERS", "15"))

CFG = {
    "lookback_days": int(os.environ.get("LOOKBACK_DAYS", "14")),
    "ec2_cpu_threshold": float(os.environ.get("EC2_CPU_THRESHOLD", "5")),
    "rds_cpu_threshold": float(os.environ.get("RDS_CPU_THRESHOLD", "20")),
    "rds_connection_threshold": float(os.environ.get("RDS_CONN_THRESHOLD", "1")),
    "snapshot_max_age_days": int(os.environ.get("SNAPSHOT_MAX_AGE_DAYS", "90")),
}


def run():
    accounts = _resolve_accounts()
    print(f"scanning {len(accounts)} account(s) across {REGIONS}")

    findings = []
    futures = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        for account_id in accounts:
            session = get_cross_account_session(account_id, ROLE_NAME)
            for region in REGIONS:
                for detector in ALL_DETECTORS:
                    futures.append(pool.submit(_run_one, detector, account_id, session, region))
        for f in as_completed(futures):
            findings.extend(f.result())

    summary = report.summarize(findings)
    csv_text = report.to_csv(findings)

    report_uri = "(REPORT_BUCKET not set)"
    if REPORT_BUCKET:
        report_uri = report.upload_csv(csv_text, REPORT_BUCKET, region=REGIONS[0])

    brief = ai_summary.generate(summary, findings)
    notify.publish(summary, brief, report_uri)

    print(brief)
    return {"summary": summary, "report_uri": report_uri}


def _run_one(detector, account_id, session, region):
    name = detector.__name__.split(".")[-1]
    try:
        return detector.detect(account_id, session, region, CFG)
    except Exception as e:
        print(f"{name} failed for {account_id}/{region}: {e}")
        return []


def _resolve_accounts():
    explicit = [a for a in os.environ.get("ACCOUNT_IDS", "").split(",") if a.strip()]
    if explicit:
        return explicit
    if os.environ.get("DISCOVER_ACCOUNTS", "false").lower() in ("1", "true", "yes"):
        return _discover_accounts()
    return [boto3.client("sts").get_caller_identity()["Account"]]


def _discover_accounts():
    org = boto3.client("organizations")
    ids = []
    for page in org.get_paginator("list_accounts").paginate():
        for acct in page["Accounts"]:
            if acct.get("Status") == "ACTIVE":
                ids.append(acct["Id"])
    return ids


if __name__ == "__main__":
    run()
