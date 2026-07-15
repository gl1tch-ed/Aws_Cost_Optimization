output "lambda_function_name" {
  value = aws_lambda_function.scanner.function_name
}

output "report_bucket" {
  value = aws_s3_bucket.reports.bucket
}

output "sns_topic_arn" {
  value = aws_sns_topic.reports.arn
}

output "schedule_expression" {
  value = aws_cloudwatch_event_rule.schedule.schedule_expression
}
