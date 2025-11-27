# Setup script for AI Teams Platform
# This script creates a virtual environment with Python 3.12 and installs dependencies

Write-Host "AI Teams Platform - Setup Script" -ForegroundColor Cyan
Write-Host "=================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python 3.12 or 3.13 is available
$pythonVersions = @("3.13", "3.12", "3.11")
$pythonCmd = $null

foreach ($version in $pythonVersions) {
    try {
        $output = py -$version --version 2>&1
        if ($LASTEXITCODE -eq 0) {
            $pythonCmd = "py -$version"
            Write-Host "✓ Found Python $version" -ForegroundColor Green
            break
        }
    } catch {
        continue
    }
}

if ($null -eq $pythonCmd) {
    Write-Host "✗ Python 3.11, 3.12, or 3.13 not found!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please install Python 3.12 or 3.13 from:" -ForegroundColor Yellow
    Write-Host "https://www.python.org/downloads/" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "During installation, make sure to check 'Add Python to PATH'" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "Step 1: Creating virtual environment..." -ForegroundColor Cyan
& $pythonCmd -m venv venv

if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Failed to create virtual environment" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Virtual environment created" -ForegroundColor Green

Write-Host ""
Write-Host "Step 2: Activating virtual environment..." -ForegroundColor Cyan
& .\venv\Scripts\Activate.ps1

Write-Host ""
Write-Host "Step 3: Upgrading pip..." -ForegroundColor Cyan
python -m pip install --upgrade pip --quiet

Write-Host ""
Write-Host "Step 4: Installing backend dependencies..." -ForegroundColor Cyan
Set-Location backend
python -m pip install -r requirements.txt

if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Failed to install dependencies" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Backend dependencies installed" -ForegroundColor Green

Set-Location ..

Write-Host ""
Write-Host "Step 5: Checking frontend dependencies..." -ForegroundColor Cyan
Set-Location frontend

if (Test-Path "node_modules") {
    Write-Host "✓ Frontend dependencies already installed" -ForegroundColor Green
} else {
    Write-Host "Installing frontend dependencies (this may take a few minutes)..." -ForegroundColor Yellow
    npm install
    if ($LASTEXITCODE -ne 0) {
        Write-Host "✗ Failed to install frontend dependencies" -ForegroundColor Red
        Write-Host "Please make sure Node.js is installed: https://nodejs.org/" -ForegroundColor Yellow
        exit 1
    }
    Write-Host "✓ Frontend dependencies installed" -ForegroundColor Green
}

Set-Location ..

Write-Host ""
Write-Host "=================================" -ForegroundColor Cyan
Write-Host "✓ Setup Complete!" -ForegroundColor Green
Write-Host "=================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Set your API key:" -ForegroundColor White
Write-Host '   $env:POE_API_KEY="your-api-key-here"' -ForegroundColor Yellow
Write-Host ""
Write-Host "2. Start the backend (in this terminal):" -ForegroundColor White
Write-Host "   cd backend" -ForegroundColor Yellow
Write-Host "   python -m uvicorn main:app --reload" -ForegroundColor Yellow
Write-Host ""
Write-Host "3. Start the frontend (in a NEW terminal):" -ForegroundColor White
Write-Host "   cd frontend" -ForegroundColor Yellow
Write-Host "   npm run dev" -ForegroundColor Yellow
Write-Host ""
Write-Host "4. Open your browser to: http://localhost:5173" -ForegroundColor White
Write-Host ""
