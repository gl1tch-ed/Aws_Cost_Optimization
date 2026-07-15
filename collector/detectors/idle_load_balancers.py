from .base import finding
from metrics import average_metric
import pricing

RESOURCE_TYPE = "LB"


def detect(account_id, session, region, cfg):
    out = []
    out += _alb_nlb(account_id, session, region, cfg)
    out += _classic(account_id, session, region)
    return out


def _alb_nlb(account_id, session, region, cfg):
    elbv2 = session.client("elbv2", region_name=region)
    days = cfg.get("lookback_days", 14)
    out = []
    paginator = elbv2.get_paginator("describe_load_balancers")
    for page in paginator.paginate():
        for lb in page["LoadBalancers"]:
            arn = lb["LoadBalancerArn"]
            if _has_healthy_targets(elbv2, arn):
                # has targets, so use traffic as a second signal
                is_alb = lb.get("Type") == "application"
                ns = "AWS/ApplicationELB" if is_alb else "AWS/NetworkELB"
                metric = "RequestCount" if is_alb else "ActiveFlowCount"
                dim = [{"Name": "LoadBalancer", "Value": _lb_dim(arn)}]
                total = average_metric(session, region, ns, metric, dim, days, stat="Sum")
                if total is None or total > 0:
                    continue
                reason = f"no {metric} over {days}d"
            else:
                reason = "no healthy targets"
            out.append(finding(
                account_id, region, RESOURCE_TYPE, lb.get("LoadBalancerName", arn),
                reason=reason,
                savings=pricing.lb_monthly(),
                details=f"type={lb.get('Type', '')}; scheme={lb.get('Scheme', '')}",
            ))
    return out


def _has_healthy_targets(elbv2, lb_arn):
    try:
        for tg in elbv2.describe_target_groups(LoadBalancerArn=lb_arn)["TargetGroups"]:
            health = elbv2.describe_target_health(TargetGroupArn=tg["TargetGroupArn"])
            for t in health.get("TargetHealthDescriptions", []):
                if t.get("TargetHealth", {}).get("State") == "healthy":
                    return True
    except Exception as e:
        print(f"target health lookup failed: {e}")
    return False


def _lb_dim(arn):
    marker = "loadbalancer/"
    return arn[arn.find(marker) + len(marker):] if marker in arn else arn


def _classic(account_id, session, region):
    elb = session.client("elb", region_name=region)
    out = []
    try:
        paginator = elb.get_paginator("describe_load_balancers")
        for page in paginator.paginate():
            for lb in page["LoadBalancerDescriptions"]:
                if lb.get("Instances"):
                    continue
                out.append(finding(
                    account_id, region, RESOURCE_TYPE, lb.get("LoadBalancerName", ""),
                    reason="classic ELB with no registered instances",
                    savings=pricing.lb_monthly(),
                    details="type=classic",
                ))
    except Exception as e:
        print(f"classic ELB scan failed: {e}")
    return out
