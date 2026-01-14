#!/bin/bash

# Gmail to Sheets - Setup Script
# This script automates the initial setup process

echo "=========================================="
echo "Gmail to Sheets - Setup Script"
echo "=========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1)
echo "Found: $python_version"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv
echo "✓ Virtual environment created"
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"
echo ""

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✓ Dependencies installed"
echo ""

# Create necessary directories
echo "Creating project directories..."
mkdir -p credentials
mkdir -p proof/screenshots
echo "✓ Directories created"
echo ""

# Check for credentials
echo "Checking for credentials..."
if [ -f "credentials/credentials.json" ]; then
    echo "✓ credentials.json found"
else
    echo "⚠ credentials.json NOT found"
    echo ""
    echo "NEXT STEPS:"
    echo "1. Go to Google Cloud Console: https://console.cloud.google.com/"
    echo "2. Create/select a project"
    echo "3. Enable Gmail API and Google Sheets API"
    echo "4. Create OAuth 2.0 credentials (Desktop app)"
    echo "5. Download credentials and save as: credentials/credentials.json"
    echo ""
fi

# Check for config
echo ""
echo "Checking configuration..."
if grep -q "SPREADSHEET_ID = ''" config.py; then
    echo "⚠ SPREADSHEET_ID not set in config.py"
    echo ""
    echo "NEXT STEPS:"
    echo "1. Create a Google Sheet: https://sheets.google.com"
    echo "2. Copy the Spreadsheet ID from URL"
    echo "3. Edit config.py and set SPREADSHEET_ID"
    echo ""
else
    echo "✓ SPREADSHEET_ID is configured"
fi

echo ""
echo "=========================================="
echo "Setup complete!"
echo "=========================================="
echo ""
echo "To run the application:"
echo "  1. Ensure credentials/credentials.json exists"
echo "  2. Set SPREADSHEET_ID in config.py"
echo "  3. Run: cd src && python main.py"
echo ""
