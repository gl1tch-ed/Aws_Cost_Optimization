terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
}

# Read-only role the management-account scanner assumes in each member account.
# Deployed once per member account. Grants describe/list + CloudWatch reads only
# - the platform never mutates or deletes anything in member accounts.
resource "aws_iam_role" "scan_role" {
  name = var.scan_role_name

  assume_role_policy = jsonencode({
    Version = "2012-10-17",
    Statement = [{
      Effect    = "Allow",
      Principal = { AWS = "arn:aws:iam::${var.management_account_id}:root" },
      Action    = "sts:AssumeRole"
    }]
  })
}

# AWS-managed read-only policy covers all describe/list calls the detectors use.
resource "aws_iam_role_policy_attachment" "readonly" {
  role       = aws_iam_role.scan_role.name
  policy_arn = "arn:aws:iam::aws:policy/ReadOnlyAccess"
}
