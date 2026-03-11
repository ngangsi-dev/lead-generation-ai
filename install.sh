#!/bin/bash

echo "Installing Lead Generation System..."
echo

echo "Step 1: Installing Python dependencies..."
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "Error installing Python packages!"
    exit 1
fi

echo
echo "Step 2: Installing Playwright browser..."
playwright install chromium
if [ $? -ne 0 ]; then
    echo "Error installing Playwright browser!"
    exit 1
fi

echo
echo "Step 3: Installing scheduler dependencies..."
pip install -r requirements_scheduler.txt
if [ $? -ne 0 ]; then
    echo "Warning: Scheduler dependencies failed to install"
    echo "You can still run the system manually"
fi

echo
echo "Step 4: Creating output directory..."
mkdir -p leads_output

echo
echo "Step 5: Setting up environment file..."
if [ ! -f ".env" ]; then
    cp ".env.example" ".env"
    echo "Environment file created. Please edit .env with your API keys."
else
    echo "Environment file already exists."
fi

echo
echo "============================================"
echo "Installation completed successfully!"
echo "============================================"
echo
echo "Next steps:"
echo "1. Edit .env file with your DeepSeek API key"
echo "2. Run a test: python lead_generation_pipeline.py --test"
echo "3. Start scheduler: python scheduler.py"
echo
echo "For help: python scheduler.py --help"
echo
