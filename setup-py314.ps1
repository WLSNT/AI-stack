# Minimal setup for Python 3.14
# This installs only the packages that work without compilation

Write-Host "AI Teams Platform - Python 3.14 Setup" -ForegroundColor Cyan
Write-Host "=======================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Installing core dependencies..." -ForegroundColor Cyan

# Install packages that don't require compilation
py -m pip install --upgrade pip

# Install in order, skipping problematic ones
py -m pip install sqlalchemy==2.0.36
py -m pip install openai==1.54.0  
py -m pip install websockets==14.1

# Try to install FastAPI and dependencies manually
Write-Host ""
Write-Host "Installing FastAPI stack..." -ForegroundColor Cyan

# Install starlette and other deps first
py -m pip install starlette==0.41.3
py -m pip install anyio
py -m pip install typing-extensions

# Install FastAPI without dependencies
py -m pip install fastapi==0.115.0 --no-deps

# Install uvicorn without the problematic [standard] extras
py -m pip install uvicorn==0.32.0 --no-deps
py -m pip install click h11

Write-Host ""
Write-Host "✓ Installation complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Note: Running without auto-reload features due to Python 3.14 limitations" -ForegroundColor Yellow
Write-Host ""
Write-Host "To start the backend:" -ForegroundColor Cyan
Write-Host '1. $env:POE_API_KEY="your-api-key"' -ForegroundColor White
Write-Host "2. cd backend" -ForegroundColor White  
Write-Host "3. py -m uvicorn main:app" -ForegroundColor White
Write-Host ""
Write-Host "Note: Use 'py -m uvicorn main:app' (without --reload) for Python 3.14" -ForegroundColor Yellow
