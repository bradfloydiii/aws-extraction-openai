provider "aws" {
  region = var.aws_region
}

locals {
  lambda_name = "${var.project_name}-extract"
}

resource "aws_s3_bucket" "ingest" {
  bucket = var.ingest_bucket_name
}

resource "aws_dynamodb_table" "records" {
  name         = var.ddb_table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "id"

  attribute {
    name = "id"
    type = "S"
  }
}

resource "aws_sqs_queue" "dlq" {
  name                      = var.dlq_name
  message_retention_seconds = 1209600
}

resource "aws_cloudwatch_log_group" "lambda" {
  name              = "/aws/lambda/${local.lambda_name}"
  retention_in_days = 14
}
resource "aws_iam_role" "lambda_role" {
  name               = "${var.project_name}-lambda-role"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Action = "sts:AssumeRole", Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" } }] })
}
resource "aws_iam_role_policy" "lambda_policy" {
  name = "${var.project_name}-lambda-policy"
  role = aws_iam_role.lambda_role.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"], Resource = "*" },
    { Effect = "Allow", Action = ["s3:GetObject", "s3:ListBucket"], Resource = [aws_s3_bucket.ingest.arn, "${aws_s3_bucket.ingest.arn}/*"] },
    { Effect = "Allow", Action = ["dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:GetItem"], Resource = aws_dynamodb_table.records.arn },
    { Effect = "Allow", Action = ["ssm:GetParameter"], Resource = "*" }
  ] })
}
resource "aws_lambda_function" "extract" {
  function_name = local.lambda_name
  role          = aws_iam_role.lambda_role.arn
  handler       = "handler.handler"
  runtime       = "python3.11"
  filename      = "lambda_extract.zip"
  environment {
    variables = {
      DDB_TABLE_NAME       = var.ddb_table_name
      OPENAI_API_KEY_PARAM = var.openai_key_param
    }
  }
  depends_on = [aws_cloudwatch_log_group.lambda]
}
resource "aws_iam_role" "sfn_role" {
  name               = "${var.project_name}-sfn-role"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Action = "sts:AssumeRole", Effect = "Allow", Principal = { Service = "states.amazonaws.com" } }] })
}
resource "aws_iam_role_policy" "sfn_policy" {
  name = "${var.project_name}-sfn-policy"
  role = aws_iam_role.sfn_role.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["lambda:InvokeFunction"], Resource = aws_lambda_function.extract.arn },
    { Effect = "Allow", Action = ["sqs:SendMessage"], Resource = aws_sqs_queue.dlq.arn }
  ] })
}
resource "aws_sfn_state_machine" "pipeline" {
  name     = "${var.project_name}-pipeline"
  role_arn = aws_iam_role.sfn_role.arn
  definition = jsonencode({
    Comment = "Doc extraction pipeline (OpenAI)",
    StartAt = "ForEachKey",
    States = {
      ForEachKey = {
        Type           = "Map",
        ItemsPath      = "$.keys",
        Parameters     = { "bucket.$" = "$.bucket", "key.$" = "$$.Map.Item.Value" },
        MaxConcurrency = 5,
        Iterator = {
          StartAt = "Extract",
          States = {
            Extract = {
              Type       = "Task",
              Resource   = aws_lambda_function.extract.arn,
              ResultPath = "$.result",
              Catch      = [{ ErrorEquals = ["States.ALL"], ResultPath = "$.error", Next = "ToDLQ" }],
              Next       = "Done"
            },
            ToDLQ = {
              Type       = "Task",
              Resource   = "arn:aws:states:::sqs:sendMessage",
              Parameters = { QueueUrl = aws_sqs_queue.dlq.id, MessageBody = { "bucket.$" = "$.bucket", "key.$" = "$.key", "error.$" = "$.error" } },
              Next       = "Done"
            },
            Done = { Type = "Succeed" }
          }
        },
        End = true
      }
    }
  })
}
output "ingest_bucket" { value = aws_s3_bucket.ingest.bucket }
output "ddb_table" { value = aws_dynamodb_table.records.name }
output "dlq_url" { value = aws_sqs_queue.dlq.id }
output "lambda_name" { value = aws_lambda_function.extract.function_name }
output "state_machine_arn" { value = aws_sfn_state_machine.pipeline.arn }
