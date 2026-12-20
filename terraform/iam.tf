data "aws_caller_identity" "current" {}

data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "app" {
  name               = "${local.name_prefix}-lambda"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
}

data "aws_iam_policy_document" "app" {
  statement {
    sid     = "RememberSentAlerts"
    actions = ["dynamodb:GetItem", "dynamodb:PutItem"]
    resources = [
      aws_dynamodb_table.sent_alerts.arn,
      aws_dynamodb_table.injury_state.arn,
    ]
  }

  statement {
    sid       = "WriteOwnLogs"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.app.arn}:*"]
  }

  statement {
    sid       = "ReadWebhooks"
    actions   = ["ssm:GetParameter"]
    resources = ["arn:aws:ssm:${var.aws_region}:${data.aws_caller_identity.current.account_id}:parameter/${var.project_name}/${var.environment}/discord-webhook-*"]
  }

  statement {
    sid       = "ReadFollows"
    actions   = ["dynamodb:Scan"]
    resources = [aws_dynamodb_table.follows.arn]
  }
}

resource "aws_iam_role_policy" "app" {
  name   = "${local.name_prefix}-lambda"
  role   = aws_iam_role.app.id
  policy = data.aws_iam_policy_document.app.json
}