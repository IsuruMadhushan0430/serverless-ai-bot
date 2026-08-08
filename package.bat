@echo off
setlocal
cd /d "%~dp0"

echo ========================================
echo Packaging Lambda function for AWS
echo ========================================

echo [1/5] Activating virtual environment...
call venv\Scripts\activate
if errorlevel 1 goto :error

echo [2/5] Installing dependencies in package folder...
if exist package rmdir /s /q package
mkdir package
rem Lambda is Linux x86_64 with Python 3.10. Download matching wheels even
rem when this script is run from Windows.
python -m pip install --upgrade --only-binary=:all: --platform manylinux2014_x86_64 --implementation cp --python-version 310 -r requirements.txt --target package
if errorlevel 1 goto :error

echo [3/5] Copying Lambda handler...
copy /y bot.py package\ >nul
if errorlevel 1 goto :error

echo [4/5] Verifying required modules...
python -c "import os, sys; sys.path.insert(0, 'package'); import async_timeout, typing_extensions, openai, requests; assert os.path.isfile('package/bot.py'); print('Dependencies verified.')"
if errorlevel 1 goto :error

echo [5/5] Creating function.zip...
if exist function.zip del /q function.zip
cd package
python -c "import os, zipfile; archive=zipfile.ZipFile('..\\function.zip', 'w', zipfile.ZIP_DEFLATED); [archive.write(os.path.join(root, name), os.path.relpath(os.path.join(root, name), '.')) for root, _, names in os.walk('.') for name in names]; archive.close()"
if errorlevel 1 goto :error
cd ..

python -c "import zipfile; archive=zipfile.ZipFile('function.zip'); assert 'bot.py' in archive.namelist(); assert 'typing_extensions.py' in archive.namelist(); print('Archive verified.')"
if errorlevel 1 goto :error

echo ========================================
echo Package created: function.zip
echo ========================================
exit /b 0

:error
echo.
echo Packaging failed. Resolve the error above and run deploy.bat again.
exit /b 1
