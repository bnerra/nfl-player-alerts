resource "aws_dynamodb_table" "sent_alerts" {
  name         = "${local.name_prefix}-sent"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "user"
  range_key    = "article_id"

  attribute {
    name = "user"
    type = "S"
  }

  attribute {
    name = "article_id"
    type = "N"
  }
}