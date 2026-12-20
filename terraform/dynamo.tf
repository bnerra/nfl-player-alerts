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

resource "aws_dynamodb_table" "injury_state" {
  name         = "${local.name_prefix}-injuries"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "user"
  range_key    = "athlete_id"

  attribute {
    name = "user"
    type = "S"
  }

  attribute {
    name = "athlete_id"
    type = "N"
  }
}

resource "aws_dynamodb_table" "follows" {
  name         = "${local.name_prefix}-follows"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "user"
  range_key    = "athlete_id"

  attribute {
    name = "user"
    type = "S"
  }

  attribute {
    name = "athlete_id"
    type = "N"
  }
}