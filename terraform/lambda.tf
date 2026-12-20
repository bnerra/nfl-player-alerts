resource "aws_cloudwatch_log_group" "app" {
  name              = "/aws/lambda/${local.name_prefix}"
  retention_in_days = 7
}

resource "aws_lambda_function" "app" {
  function_name    = local.name_prefix
  role             = aws_iam_role.app.arn
  filename         = "${path.module}/../build/app.zip"
  source_code_hash = filebase64sha256("${path.module}/../build/app.zip")
  runtime          = "python3.13"
  handler          = "app.handler"
  architectures    = ["x86_64"]
  timeout          = 60
  memory_size      = 512

  environment {
    variables = {
      TABLE_NAME         = aws_dynamodb_table.sent_alerts.name
      PARAM_PREFIX       = "/${var.project_name}/${var.environment}"
      INJURY_TABLE_NAME  = aws_dynamodb_table.injury_state.name
      FOLLOWS_TABLE_NAME = aws_dynamodb_table.follows.name
    }
  }

  logging_config {
    log_format = "Text"
    log_group  = aws_cloudwatch_log_group.app.name
  }
}