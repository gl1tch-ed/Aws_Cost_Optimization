terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.2.0"
    }
  }
}

provider "aws" {
  region = var.region
}

data "aws_caller_identity" "current" {}

# ---------------------------------------------------------------------------
# Report storage
# ---------------------------------------------------------------------------
resource "aws_s3_bucket" "reports" {
  bucket = var.report_bucket_name
}

resource "aws_s3_bucket_public_access_block" "reports_block" {
  bucket                  = aws_s3_bucket.reports.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "reports_versioning" {
  bucket = aws_s3_bucket.reports.id
  versioning_configuration {
    status = "Enabled"
  }
}

# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------
resource "aws_sns_topic" "reports" {
  name = var.sns_topic_name
}

resource "aws_sns_topic_subscription" "email" {
  for_each  = toset(var.notification_emails)
  topic_arn = aws_sns_topic.reports.arn
  protocol  = "email"
  endpoint  = each.value
}

# ---------------------------------------------------------------------------
# IAM for the scanner Lambda (least privilege)
# ---------------------------------------------------------------------------
resource "aws_iam_role" "lambda_role" {
  name = "cost-optimizer-lambda-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17",
    Statement = [{
      Action    = "sts:AssumeRole",
      Effect    = "Allow",
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "lambda_policy" {
  role = aws_iam_role.lambda_role.id
  policy = jsonencode({
    Version = "2012-10-17",
    Statement = [
      # Write reports.
      {
        Effect   = "Allow",
        Action   = ["s3:PutObject"],
        Resource = "${aws_s3_bucket.reports.arn}/*"
      },
      # Notify.
      {
        Effect   = "Allow",
        Action   = ["sns:Publish"],
        Resource = aws_sns_topic.reports.arn
      },
      # AI executive summary.
      {
        Effect   = "Allow",
        Action   = ["bedrock:InvokeModel"],
        Resource = "arn:aws:bedrock:${var.region}::foundation-model/${var.bedrock_model_id}"
      },
      # Discover accounts (only needed when DISCOVER_ACCOUNTS=true).
      {
        Effect   = "Allow",
        Action   = ["organizations:ListAccounts"],
        Resource = "*"
      },
      # Assume the read-only scan role in member accounts only.
      {
        Effect = "Allow",
        Action = ["sts:AssumeRole"],
        Resource = [
          for account_id in var.member_account_ids :
          "arn:aws:iam::${account_id}:role/${var.member_role_name}"
        ]
      },
      # Own logs.
      {
        Effect = "Allow",
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ],
        Resource = "arn:aws:logs:${var.region}:${data.aws_caller_identity.current.account_id}:*"
      }
    ]
  })
}

# ---------------------------------------------------------------------------
# Scanner Lambda (packages the whole collector/ directory)
# ---------------------------------------------------------------------------
data "archive_file" "lambda_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../../collector"
  output_path = "${path.module}/build/cost_optimizer.zip"
}

resource "aws_lambda_function" "scanner" {
  function_name    = "cost-optimizer-scanner"
  filename         = data.archive_file.lambda_zip.output_path
  handler          = "handler.lambda_handler"
  runtime          = "python3.12"
  role             = aws_iam_role.lambda_role.arn
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  timeout          = 900
  memory_size      = 512

  environment {
    variables = {
      REPORT_BUCKET      = aws_s3_bucket.reports.bucket
      SNS_TOPIC_ARN      = aws_sns_topic.reports.arn
      MEMBER_ROLE_NAME   = var.member_role_name
      REGIONS            = join(",", var.scan_regions)
      ACCOUNT_IDS        = join(",", var.member_account_ids)
      DISCOVER_ACCOUNTS  = var.discover_accounts ? "true" : "false"
      ENABLE_AI_SUMMARY  = var.enable_ai_summary ? "true" : "false"
      BEDROCK_MODEL_ID   = var.bedrock_model_id
      BEDROCK_REGION     = var.region
      LOOKBACK_DAYS      = tostring(var.lookback_days)
      SNAPSHOT_MAX_AGE_DAYS = tostring(var.snapshot_max_age_days)
    }
  }
}

# ---------------------------------------------------------------------------
# Schedule: run the scan every 6 months (1st of January & July, 06:00 UTC)
# ---------------------------------------------------------------------------
resource "aws_cloudwatch_event_rule" "schedule" {
  name                = "cost-optimizer-schedule"
  description         = "Run the AWS cost-optimization scan every 6 months"
  schedule_expression = var.schedule_expression
}

resource "aws_cloudwatch_event_target" "lambda" {
  rule      = aws_cloudwatch_event_rule.schedule.name
  target_id = "cost-optimizer-lambda"
  arn       = aws_lambda_function.scanner.arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowEventBridgeInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.scanner.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.schedule.arn
}
