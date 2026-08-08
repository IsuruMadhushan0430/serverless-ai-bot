@echo off
setlocal

echo ========================================
echo Deploying Serverless AI Bot
echo ========================================

echo [1/6] Packaging code...
call "%~dp0package.bat"
if errorlevel 1 goto :error

echo [2/6] Moving to Terraform directory...
cd /d "%~dp0terraform"
if errorlevel 1 goto :error

echo [3/6] Validating AWS credentials...
aws sts get-caller-identity >nul
if errorlevel 1 (
  echo.
  echo AWS credentials could not be validated.
  echo Configure valid credentials with "aws configure" or set AWS_PROFILE,
  echo then run this script again.
  goto :error
)

echo [4/6] Initializing Terraform...
terraform init
if errorlevel 1 goto :error

echo [5/6] Planning deployment...
terraform plan -out=tfplan
if errorlevel 1 goto :error

echo [6/6] Applying deployment...
terraform apply tfplan
if errorlevel 1 goto :error

echo ========================================
echo Deployment complete!
echo ========================================

echo Getting API Gateway URL...
terraform output api_gateway_url
if errorlevel 1 goto :error

echo ========================================
echo Next steps:
echo 1. Copy the API Gateway URL above
echo 2. Set webhook with:
echo    curl -X POST "https://api.telegram.org/botYOUR_TOKEN/setWebhook?url=YOUR_URL"
echo ========================================
pause
exit /b 0

:error
echo.
echo Deployment failed. Resolve the error above and run deploy.bat again.
pause
exit /b 1
