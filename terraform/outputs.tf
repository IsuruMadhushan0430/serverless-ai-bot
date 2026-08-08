output "api_gateway_url" {
  description = "The URL of the API Gateway"
  value       = "https://${aws_api_gateway_rest_api.telegram_api.id}.execute-api.${var.aws_region}.amazonaws.com/${aws_api_gateway_stage.prod.stage_name}/webhook"
}

output "lambda_function_name" {
  description = "The name of the Lambda function"
  value       = aws_lambda_function.ai_bot.function_name
}