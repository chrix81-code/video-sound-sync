#!/bin/bash
# Quick setup script for Video Sound Sync

set -e  # Exit on error

echo "=========================================="
echo "Video Sound Sync - Setup"
echo "=========================================="
echo

# Check Python version
echo "Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
REQUIRED_VERSION="3.8"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "❌ Python 3.8 or higher is required"
    echo "   Current version: $PYTHON_VERSION"
    exit 1
fi
echo "✓ Python $PYTHON_VERSION"

# Check OpenAI API key
echo
echo "Checking OpenAI API key..."
if [ -z "$OPENAI_API_KEY" ]; then
    echo "⚠️  OPENAI_API_KEY not set"
    echo
    read -p "Enter your OpenAI API key (or press Enter to skip): " api_key
    if [ ! -z "$api_key" ]; then
        export OPENAI_API_KEY="$api_key"
        echo "export OPENAI_API_KEY=\"$api_key\"" >> ~/.bashrc
        echo "✓ API key set and saved to ~/.bashrc"
    else
        echo "⚠️  Skipped. Set it later with: export OPENAI_API_KEY='your-key'"
    fi
else
    echo "✓ OPENAI_API_KEY is set"
fi

# Create virtual environment
echo
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Activate virtual environment
echo
echo "Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"

# Install dependencies
echo
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✓ Dependencies installed"

# Test imports
echo
echo "Testing installation..."
python3 << EOF
try:
    import cv2
    import pandas
    import torch
    import faiss
    print("✓ All core modules imported successfully")
except ImportError as e:
    print(f"❌ Import error: {e}")
    exit(1)
EOF

# Create necessary directories
echo
echo "Creating directories..."
mkdir -p analysis
mkdir -p openai_results
mkdir -p scene_samples_rag
echo "✓ Directories created"

echo
echo "=========================================="
echo "✓ Setup complete!"
echo "=========================================="
echo
echo "Next steps:"
echo "1. Activate the virtual environment: source venv/bin/activate"
echo "2. Run: python cut_detector.py your_video.mp4"
echo "3. Check README.md for the full workflow"
echo
echo "For help: python cut_detector.py --help"
echo
