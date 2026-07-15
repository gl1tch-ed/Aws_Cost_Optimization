import main as collector


def lambda_handler(event, context):
    result = collector.run()
    return {
        "status": "ok",
        "total_monthly_savings": result["summary"]["total_monthly_savings"],
        "resources_flagged": result["summary"]["count"],
        "report_uri": result["report_uri"],
    }
