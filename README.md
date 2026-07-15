# AWS Cost Optimizer

Serverless multi-account tool that scans AWS accounts for wasted spend,
estimates the monthly savings, drops a CSV report in S3 and sends a summary
over SNS. Runs on a schedule (every 6 months by default). Read-only: it reports
opportunities, it doesn't delete anything.

## What it checks

- Idle EC2 (running, sustained low CPU)
- Unattached EBS volumes (status `available`)
- Snapshots older than a cutoff (default 90 days)
- Idle load balancers (no healthy targets or no traffic; classic ELB with no instances)
- Unused Elastic IPs (allocated but not associated)
- Over-provisioned RDS (low CPU + few connections, downsize candidates)

Each finding includes a rough monthly saving so the report can be sorted by impact.

## How it fits together

```
EventBridge (schedule)  ->  Lambda  ->  assume read-only role per account (STS)
                                     ->  run detectors across accounts x regions
                                     ->  write CSV to S3
                                     ->  Bedrock summary (optional)
                                     ->  SNS (email/Slack)
```

The tool runs in a management account and assumes a read-only role in each
member account. Accounts can be listed explicitly or pulled from AWS
Organizations.

## Layout

```
collector/            Lambda package
  handler.py          entry point
  main.py             orchestration
  aws_session.py      cross-account assume-role
  metrics.py          CloudWatch helpers
  pricing.py          cost estimates
  report.py           CSV + S3
  ai_summary.py       Bedrock summary (optional)
  notify.py           SNS
  detectors/          one module per check
terraform/
  management-account/ Lambda, S3, SNS, IAM, schedule
  member-account/     read-only scan role
```

## Deploy

Needs Terraform >= 1.5 and AWS creds for the management account. Bedrock model
access is only required if you keep the AI summary on.

Member accounts (once each):

```
cd terraform/member-account
terraform init
terraform apply -var management_account_id=<MGMT_ACCOUNT_ID>
```

Management account:

```
cd terraform/management-account
cp terraform.tfvars.example terraform.tfvars   # edit it
terraform init
terraform apply
```

Confirm the SNS email subscription. To run it now instead of waiting for the
schedule:

```
aws lambda invoke --function-name cost-optimizer-scanner /dev/stdout
```

## Config

Set in `terraform.tfvars`:

- `scan_regions` - regions to check per account
- `member_account_ids` - accounts to scan (keep real ids out of git; use a local tfvars)
- `discover_accounts` - use Organizations instead of a list
- `schedule_expression` - default `cron(0 6 1 1,7 ? *)` (every 6 months)
- `enable_ai_summary` - Bedrock brief on/off
- `lookback_days`, `snapshot_max_age_days` - detector tuning

## Notes

Cost numbers in `pricing.py` are rough us-east-1 list prices, used only to rank
findings. Use the Price List API or Cost Explorer for exact figures.

IAM is scoped down: the Lambda can write to the report bucket, publish to the
topic, call the one Bedrock model, list org accounts, and assume only the named
member roles. Member roles are read-only. Real account ids, bucket names and
emails go in a git-ignored `terraform.tfvars`; only the `.example` is committed.
