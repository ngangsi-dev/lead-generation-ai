@echo off
echo Activating Lead Generation Virtual Environment...
echo.
call "%~dp0lead_gen_env\Scripts\activate.bat"
echo.
echo Virtual environment activated!
echo Python location: %~dp0lead_gen_env\Scripts\python.exe
echo.
echo Available commands:
echo   python test_setup.py                    - Test system setup
echo   python lead_generation_pipeline.py --test  - Run test pipeline
echo   python lead_generation_pipeline.py         - Run full pipeline
echo   python scheduler.py                        - Start scheduler
echo   python scheduler.py --help                 - Show scheduler help
echo.
echo To deactivate: type 'deactivate'
echo.
cmd /k
