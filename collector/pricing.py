# Rough monthly $ estimates, us-east-1 on-demand list prices. Used only to rank
# findings by impact, not for billing. Swap in the Price List API if you need
# exact numbers.

HOURS = 730

EBS_GB_MONTH = 0.08          # gp3
SNAPSHOT_GB_MONTH = 0.05
EIP_MONTH = 0.005 * HOURS    # ~3.65 when unassociated
LB_MONTH = 0.0225 * HOURS    # ALB/NLB base hourly, LCU not included

EC2_HOURLY = {
    "t3.micro": 0.0104, "t3.small": 0.0208, "t3.medium": 0.0416,
    "t3.large": 0.0832, "t3.xlarge": 0.1664, "t3.2xlarge": 0.3328,
    "m5.large": 0.096, "m5.xlarge": 0.192, "m5.2xlarge": 0.384,
    "c5.large": 0.085, "c5.xlarge": 0.17, "r5.large": 0.126,
}
RDS_HOURLY = {
    "db.t3.micro": 0.017, "db.t3.small": 0.034, "db.t3.medium": 0.068,
    "db.t3.large": 0.136, "db.m5.large": 0.171, "db.m5.xlarge": 0.342,
    "db.r5.large": 0.24, "db.r5.xlarge": 0.48,
}

EC2_DEFAULT = 0.10
RDS_DEFAULT = 0.15


def ec2_monthly(instance_type):
    return round(EC2_HOURLY.get(instance_type, EC2_DEFAULT) * HOURS, 2)


def rds_monthly(instance_class):
    return round(RDS_HOURLY.get(instance_class, RDS_DEFAULT) * HOURS, 2)


def ebs_monthly(size_gb):
    return round((size_gb or 0) * EBS_GB_MONTH, 2)


def snapshot_monthly(size_gb):
    return round((size_gb or 0) * SNAPSHOT_GB_MONTH, 2)


def eip_monthly():
    return round(EIP_MONTH, 2)


def lb_monthly():
    return round(LB_MONTH, 2)
