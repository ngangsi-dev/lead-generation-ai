# Quick Start Guide for Lead Generation System

## ✅ Virtual Environment Successfully Created!

Your virtual environment `lead_gen_env` has been created and all dependencies are installed.

### 🚀 How to Use the System:

#### Option 1: Using the Activation Script (Recommended)
```cmd
# Double-click on activate_env.bat or run:
activate_env.bat
```

#### Option 2: Manual Activation
```powershell
# Activate the virtual environment
.\lead_gen_env\Scripts\Activate.ps1

# Run commands
python test_setup.py
python lead_generation_pipeline.py --test
```

#### Option 3: Direct Execution (without activation)
```powershell
# Use the full path to python
& "C:\Users\Code Farm\Desktop\scripts\W\lead_gen_env\Scripts\python.exe" test_setup.py
```

### 📝 Next Steps:

1. **Configure your DeepSeek API key** in the `.env` file:
   ```
   DEEPSEEK_API_KEY=your_actual_api_key_here
   ```

2. **Test the system**:
   ```cmd
   python test_setup.py
   python lead_generation_pipeline.py --test
   ```

3. **Run the full pipeline**:
   ```cmd
   python lead_generation_pipeline.py
   ```

4. **Start the automated scheduler**:
   ```cmd
   python scheduler.py
   ```

### 🛠️ Troubleshooting:

If you get import errors, make sure you're using the virtual environment:
- Check that you see `(lead_gen_env)` in your command prompt
- Or use the full path to the Python executable

### 📁 Files Created:
- `lead_gen_env/` - Virtual environment folder
- `leads_output/` - Output directory for CSV files
- All dependencies installed and tested ✅

The system is now ready to use! 🎉
