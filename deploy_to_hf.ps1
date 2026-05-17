# Quick setup script for deploying to Hugging Face Spaces (Windows PowerShell)
# Run: powershell -ExecutionPolicy Bypass -File deploy_to_hf.ps1

Write-Host "AI Tutor Agent - Hugging Face Spaces Deployment" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host ""

# Check if git is installed
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "[ERROR] Git is not installed. Please install git first: https://git-scm.com/" -ForegroundColor Red
    exit 1
}

# Check if HF CLI is installed
if (-not (Get-Command huggingface-cli -ErrorAction SilentlyContinue)) {
    Write-Host "[WARNING] huggingface-hub is not installed." -ForegroundColor Yellow
    Write-Host "Install it with: pip install huggingface-hub" -ForegroundColor Yellow
    Write-Host ""
}

# Get HF username
$HF_USERNAME = Read-Host "Enter your Hugging Face username"
$SPACE_NAME = Read-Host "Enter your space name (default: ai-tutor-agent)"
if ([string]::IsNullOrWhiteSpace($SPACE_NAME)) {
    $SPACE_NAME = "ai-tutor-agent"
}

Write-Host ""
Write-Host "Creating space: https://huggingface.co/spaces/$HF_USERNAME/$SPACE_NAME" -ForegroundColor Cyan
Write-Host ""

# Initialize git if not already
if (-not (Test-Path ".git")) {
    Write-Host "[SETUP] Initializing git repository..." -ForegroundColor Yellow
    & git init
    & git config user.email "you@example.com"
    & git config user.name "Your Name"
}

# Add HF remote
Write-Host "[SETUP] Adding Hugging Face remote..." -ForegroundColor Yellow
try {
    & git remote remove origin
} catch {
    # Ignore if remote doesn't exist
}
& git remote add origin "https://huggingface.co/spaces/$HF_USERNAME/$SPACE_NAME"

# Add and commit
Write-Host "[SETUP] Staging files..." -ForegroundColor Yellow
& git add .

Write-Host "[SETUP] Committing..." -ForegroundColor Yellow
try {
    & git commit -m "Initial AI Tutor Agent deployment"
} catch {
    Write-Host "No changes to commit" -ForegroundColor Gray
}

# Push
Write-Host "[SETUP] Pushing to Hugging Face..." -ForegroundColor Yellow
try {
    & git push -u origin main
} catch {
    Write-Host "Trying branch 'master'..." -ForegroundColor Gray
    & git push -u origin master
}

Write-Host ""
Write-Host "[SUCCESS] Deployment started!" -ForegroundColor Green
Write-Host "Space URL: https://huggingface.co/spaces/$HF_USERNAME/$SPACE_NAME" -ForegroundColor Green
Write-Host ""
Write-Host "[IMPORTANT] Set your ANTHROPIC_API_KEY in Settings > Variables and secrets!" -ForegroundColor Yellow
Write-Host ""
