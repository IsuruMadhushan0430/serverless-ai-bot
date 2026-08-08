# Serverless Telegram AI Bot

A Telegram chatbot deployed as an AWS Lambda function behind API Gateway. It sends chat-completion requests to Hugging Face Inference Providers.

## Prerequisites

- Python and a local virtual environment in `venv/`
- Terraform
- AWS CLI configured with credentials that can manage Lambda, IAM, and API Gateway
- A Telegram bot token and a Hugging Face token with Inference Providers permission

## Configure

Copy the example variables file and add your own credentials. Do not commit this file.

```bat
copy terraform\terraform.tfvars.example terraform\terraform.tfvars
```

Set `telegram_bot_token`, `hf_api_key`, and an `hf_model` that is available through your enabled Hugging Face providers.

## Deploy

```bat
deploy.bat
```

The script builds a Linux-compatible Lambda archive, validates AWS credentials, and applies the Terraform configuration. It prints the API Gateway webhook URL after deployment.

## Set the Telegram webhook

```text
https://api.telegram.org/botYOUR_TELEGRAM_TOKEN/setWebhook?url=YOUR_API_GATEWAY_URL
```

## Security

Never commit `terraform/terraform.tfvars`, Terraform state files, API tokens, or generated ZIP files. They are excluded by `.gitignore`.
