variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "project_name" {
  type    = string
  default = "ai-extract"
}

variable "ingest_bucket_name" {
  type    = string
  default = "ai-extract-ingest-test"
}

variable "ddb_table_name" {
  type    = string
  default = "ai-extract-records"
}

variable "dlq_name" {
  type    = string
  default = "ai-extract-dlq"
}

variable "openai_key_param" {
  type    = string
  default = "/ai/extract/openai_api_key"
}
