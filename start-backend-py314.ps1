# Start backend for Python 3.14 (without auto-reload)

Write-Host "Starting AI Teams Backend (Python 3.14)..." -ForegroundColor Cyan
Write-Host ""

if (-not $env:POE_API_KEY) {
    Write-Host "⚠ Warning: POE_API_KEY not set!" -ForegroundColor Yellow
    Write-Host 'Set it with: $env:POE_API_KEY="your-api-key"' -ForegroundColor White
    Write-Host ""
}

Write-Host "Starting backend server..." -ForegroundColor Cyan
Write-Host "Backend: http://localhost:8000" -ForegroundColor Green
Write-Host "API docs: http://localhost:8000/docs" -ForegroundColor Green
Write-Host ""
Write-Host "Note: Auto-reload disabled (Python 3.14 limitation)" -ForegroundColor Yellow
Write-Host "Restart manually after code changes" -ForegroundColor Yellow
Write-Host ""

Set-Location backend
py -m uvicorn main:app --host 0.0.0.0 --port 8000
