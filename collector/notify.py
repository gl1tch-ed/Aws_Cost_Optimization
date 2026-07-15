import os

import boto3

SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN")
REGION = os.environ.get("AWS_REGION", "us-east-1")


def publish(summary, brief, report_uri):
    if not SNS_TOPIC_ARN:
        print("SNS not configured, skipping notification")
        return
    subject = f"AWS Cost Report - ~${summary['total_monthly_savings']}/mo potential"[:100]
    body = (
        f"{brief}\n\n"
        f"Resources flagged: {summary['count']}\n"
        f"Full report: {report_uri}\n"
    )
    try:
        boto3.client("sns", region_name=REGION).publish(
            TopicArn=SNS_TOPIC_ARN, Subject=subject, Message=body
        )
    except Exception as e:
        print(f"sns publish failed: {e}")
