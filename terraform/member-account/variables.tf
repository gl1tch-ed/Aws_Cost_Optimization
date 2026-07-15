variable "region" {
  default = "us-east-1"
}

# Confidential: pass the real management account id at deploy time
# (-var or a git-ignored tfvars). Do not hard-code it in source control.
variable "management_account_id" {
  description = "Account id where the cost-optimizer platform runs."
  type        = string
}

variable "scan_role_name" {
  default = "CostOptimizerScanRole"
}
