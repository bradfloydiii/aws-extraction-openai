# AWS Doc → API Extraction Pipeline (OpenAI)


**Architecture**
- **S3 ingest bucket** — upload JSON or TXT.
- **Step Functions** — Map over input keys; per item call `extract` Lambda.
- **Lambda (extract)** — fetches S3 object, calls OpenAI for JSON extraction, validates, writes to DynamoDB.
- **SQS DLQ** — failures with context.
- **DynamoDB** — typed records.

Deploy:
1) Edit `infra/terraform/variables.tf` (change bucket name)
2) `cd infra/terraform && terraform init && terraform apply`
3) Put OpenAI key in SSM: `aws ssm put-parameter --name "/ai/extract/openai_api_key" --type "SecureString" --value "sk-..."`
