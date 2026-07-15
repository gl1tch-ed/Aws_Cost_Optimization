import json
import os

import boto3

MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20240620-v1:0")
REGION = os.environ.get("BEDROCK_REGION", os.environ.get("AWS_REGION", "us-east-1"))
ENABLED = os.environ.get("ENABLE_AI_SUMMARY", "true").lower() in ("1", "true", "yes")

SYSTEM = (
    "You are a FinOps analyst. Given a JSON summary of AWS cost findings, write a "
    "short executive brief (~150 words): total potential monthly savings, the top "
    "categories, and what to action first. Do not invent numbers."
)


def generate(summary, findings):
    if not ENABLED:
        return _template(summary)
    payload = json.dumps({"summary": summary, "top_findings": findings[:20]}, default=str)
    try:
        client = boto3.client("bedrock-runtime", region_name=REGION)
        resp = client.converse(
            modelId=MODEL_ID,
            system=[{"text": SYSTEM}],
            messages=[{"role": "user", "content": [{"text": payload}]}],
            inferenceConfig={"temperature": 0.2, "maxTokens": 400},
        )
        return resp["output"]["message"]["content"][0]["text"].strip()
    except Exception as e:
        print(f"bedrock summary failed, using template: {e}")
        return _template(summary)


def _template(summary):
    lines = [f"Potential savings: ${summary['total_monthly_savings']}/month "
             f"across {summary['count']} resources."]
    for rtype, agg in sorted(summary["by_type"].items(), key=lambda kv: kv[1]["savings"], reverse=True):
        lines.append(f"  {rtype}: {agg['count']} resources, ~${agg['savings']}/month")
    return "\n".join(lines)
