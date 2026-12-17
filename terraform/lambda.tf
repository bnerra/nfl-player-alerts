resource "aws_cloudwatch_log_group" "app" {
  name              = "/aws/lambda/${local.name_prefix}"
  retention_in_days = 7
}