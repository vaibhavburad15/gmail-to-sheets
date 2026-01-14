#!/bin/bash

# Gmail to Sheets - Run Script
# Quick script to run the application

echo "Starting Gmail to Sheets..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "Run ./setup.sh first"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check for credentials
if [ ! -f "credentials/credentials.json" ]; then
    echo "❌ credentials.json not found!"
    echo "Place your OAuth credentials in credentials/credentials.json"
    exit 1
fi

# Check for config
if grep -q "SPREADSHEET_ID = ''" config.py; then
    echo "❌ SPREADSHEET_ID not configured!"
    echo "Edit config.py and set your Google Sheet ID"
    exit 1
fi

# Run the application
cd src
python main.py

# Capture exit code
exit_code=$?

cd ..

if [ $exit_code -eq 0 ]; then
    echo ""
    echo "✓ Application completed successfully"
else
    echo ""
    echo "❌ Application exited with errors"
    echo "Check gmail_to_sheets.log for details"
fi

exit $exit_code
