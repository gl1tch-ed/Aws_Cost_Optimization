# NOTE: <ACCOUNT_ID> is a placeholder. The real state bucket / account id is
# confidential - set it locally and do not commit it to source control.
terraform {
  backend "s3" {
    bucket       = "cost-optimizer-tfstate-<ACCOUNT_ID>"
    key          = "management-account.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true # S3 native locking
  }
}
