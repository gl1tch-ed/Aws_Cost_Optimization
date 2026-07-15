from datetime import datetime, timezone, timedelta


def average_metric(session, region, namespace, metric_name, dimensions, days, stat="Average"):
    cw = session.client("cloudwatch", region_name=region)
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)
    try:
        resp = cw.get_metric_statistics(
            Namespace=namespace,
            MetricName=metric_name,
            Dimensions=dimensions,
            StartTime=start,
            EndTime=end,
            Period=3600,
            Statistics=[stat],
        )
    except Exception as e:
        print(f"{metric_name} lookup failed: {e}")
        return None
    points = resp.get("Datapoints", [])
    if not points:
        return None
    return sum(p[stat] for p in points) / len(points)
