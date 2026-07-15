variable "region" {
  description = "Region the platform (Lambda/S3/SNS) is deployed in."
  default     = "us-east-1"
}

variable "scan_regions" {
  description = "Regions the scanner inspects in each account."
  type        = list(string)
  default     = ["us-east-1"]
}

variable "report_bucket_name" {
  description = "S3 bucket for cost-optimization CSV reports (must be globally unique)."
  type        = string
}

variable "sns_topic_name" {
  default = "cost-optimizer-reports"
}

variable "notification_emails" {
  description = "Recipients of the report notification."
  type        = list(string)
  default     = []
}

# Confidential: supply real member account ids at deploy time via a git-ignored
# terraform.tfvars or a CI secret. Never commit real account ids to source control.
variable "member_account_ids" {
  description = "Accounts to scan (empty + discover_accounts=true uses Organizations)."
  type        = list(string)
  default     = []
}

variable "discover_accounts" {
  description = "Discover accounts via AWS Organizations instead of listing them."
  type        = bool
  default     = false
}

variable "member_role_name" {
  description = "Read-only scan role deployed in each member account."
  default     = "CostOptimizerScanRole"
}

variable "schedule_expression" {
  description = "EventBridge schedule. Default = every 6 months (Jan & Jul, 1st, 06:00 UTC)."
  default     = "cron(0 6 1 1,7 ? *)"
}

variable "enable_ai_summary" {
  description = "Generate an AI executive brief with Bedrock."
  type        = bool
  default     = true
}

variable "bedrock_model_id" {
  default = "anthropic.claude-3-5-sonnet-20240620-v1:0"
}

variable "lookback_days" {
  description = "Metric lookback window for idle/over-provisioned detection."
  type        = number
  default     = 14
}

variable "snapshot_max_age_days" {
  description = "Snapshots older than this are flagged."
  type        = number
  default     = 90
}
