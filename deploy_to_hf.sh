#!/usr/bin/env bash
# Quick setup script for deploying to Hugging Face Spaces
# Run: bash deploy_to_hf.sh

set -e

echo "🚀 AI Tutor Agent - Hugging Face Spaces Deployment"
echo "=================================================="
echo ""

# Check if git is installed
if ! command -v git &> /dev/null; then
    echo "❌ Git is not installed. Please install git first: https://git-scm.com/"
    exit 1
fi

# Check if HF CLI is installed
if ! command -v huggingface-cli &> /dev/null; then
    echo "⚠️  huggingface-hub is not installed."
    echo "Install it with: pip install huggingface-hub"
    echo ""
fi

# Get HF username
read -p "Enter your Hugging Face username: " HF_USERNAME
read -p "Enter your space name (default: ai-tutor-agent): " SPACE_NAME
SPACE_NAME=${SPACE_NAME:-ai-tutor-agent}

echo ""
echo "Creating space: https://huggingface.co/spaces/$HF_USERNAME/$SPACE_NAME"
echo ""

# Initialize git if not already
if [ ! -d ".git" ]; then
    echo "📦 Initializing git repository..."
    git init
    git config user.email "you@example.com"
    git config user.name "Your Name"
fi

# Add HF remote
echo "🔗 Adding Hugging Face remote..."
git remote remove origin 2>/dev/null || true
git remote add origin https://huggingface.co/spaces/$HF_USERNAME/$SPACE_NAME

# Add and commit
echo "📝 Staging files..."
git add .

echo "💾 Committing..."
git commit -m "Initial AI Tutor Agent deployment" || echo "No changes to commit"

# Push
echo "🚀 Pushing to Hugging Face..."
git push -u origin main 2>/dev/null || git push -u origin master

echo ""
echo "✅ Deployment started!"
echo "   Space URL: https://huggingface.co/spaces/$HF_USERNAME/$SPACE_NAME"
echo ""
echo "⚠️  Don't forget to set your ANTHROPIC_API_KEY in Settings → Variables and secrets!"
echo ""
