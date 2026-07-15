from .base import finding
from . import (
    idle_ec2,
    unattached_ebs,
    old_snapshots,
    idle_load_balancers,
    unused_eips,
    overprovisioned_rds,
)

ALL_DETECTORS = [
    idle_ec2,
    unattached_ebs,
    old_snapshots,
    idle_load_balancers,
    unused_eips,
    overprovisioned_rds,
]

__all__ = ["finding", "ALL_DETECTORS"]
