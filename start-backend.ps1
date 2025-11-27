# Start script for AI Teams Platform (Backend)
# Run this AFTER setup.ps1

Write-Host "Starting AI Teams Backend..." -ForegroundColor Cyan
Write-Host ""

# Check if virtual environment exists
if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "✗ Virtual environment not found!" -ForegroundColor Red
    Write-Host "Please run setup.ps1 first" -ForegroundColor Yellow
    exit 1
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Cyan
& .\venv\Scripts\Activate.ps1

# Check for API key
if (-not $env:POE_API_KEY) {
    Write-Host ""
    Write-Host "⚠ Warning: POE_API_KEY not set!" -ForegroundColor Yellow
    Write-Host "Set it with: " -ForegroundColor Yellow
    Write-Host '$env:POE_API_KEY="your-api-key-here"' -ForegroundColor White
    Write-Host ""
    $continue = Read-Host "Continue anyway? (y/n)"
    if ($continue -ne "y") {
        exit 0
    }
}

Write-Host ""
Write-Host "Starting backend server..." -ForegroundColor Cyan
Write-Host "Backend will be available at: http://localhost:8000" -ForegroundColor Green
Write-Host "API docs at: http://localhost:8000/docs" -ForegroundColor Green
Write-Host ""
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

Set-Location backend
python -m uvicorn main:app --reload
