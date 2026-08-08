variable "aws_region" {
  description = "AWS region to deploy resources"
  type        = string
  default     = "us-east-1"
}

variable "bot_name" {
  description = "Name of the bot (used for resource naming)"
  type        = string
  default     = "ai-bot"
}

variable "telegram_bot_token" {
  description = "Telegram bot token from @BotFather"
  type        = string
  sensitive   = true
}

variable "hf_api_key" {
  description = "Hugging Face API key"
  type        = string
  sensitive   = true
}

variable "hf_model" {
  description = "Hugging Face model to use"
  type        = string
  default     = "Qwen/Qwen2.5-7B-Instruct-1M"
}
