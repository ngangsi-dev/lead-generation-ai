"""
Comprehensive test to identify all errors in the lead generation project
"""
import sys
import os
from pathlib import Path

# Add current directory to path
sys.path.append(str(Path(__file__).parent))

def test_imports():
    """Test all module imports"""
    print("=" * 60)
    print("Testing Module Imports...")
    print("=" * 60)
    
    errors = []
    
    try:
        import google_scraper
        print("✅ google_scraper imported successfully")
    except Exception as e:
        errors.append(f"❌ google_scraper: {e}")
        print(errors[-1])
    
    try:
        import alternative_scraper
        print("✅ alternative_scraper imported successfully")
    except Exception as e:
        errors.append(f"❌ alternative_scraper: {e}")
        print(errors[-1])
    
    try:
        import ai_processor
        print("✅ ai_processor imported successfully")
    except Exception as e:
        errors.append(f"❌ ai_processor: {e}")
        print(errors[-1])
    
    try:
        import csv_exporter
        print("✅ csv_exporter imported successfully")
    except Exception as e:
        errors.append(f"❌ csv_exporter: {e}")
        print(errors[-1])
    
    try:
        import advanced_search_strategies
        print("✅ advanced_search_strategies imported successfully")
    except Exception as e:
        errors.append(f"❌ advanced_search_strategies: {e}")
        print(errors[-1])
    
    try:
        import lead_generation_pipeline
        print("✅ lead_generation_pipeline imported successfully")
    except Exception as e:
        errors.append(f"❌ lead_generation_pipeline: {e}")
        print(errors[-1])
    
    return errors

def test_dependencies():
    """Test all required dependencies"""
    print("\n" + "=" * 60)
    print("Testing Dependencies...")
    print("=" * 60)
    
    errors = []
    dependencies = [
        'playwright',
        'pandas',
        'requests',
        'numpy',
        'dotenv',
        'colorama',
        'loguru',
        'aiofiles',
        'schedule',
        'apscheduler'
    ]
    
    for dep in dependencies:
        try:
            module_name = 'python-dotenv' if dep == 'dotenv' else dep
            __import__(dep)
            print(f"✅ {dep} installed")
        except ImportError as e:
            errors.append(f"❌ {dep}: Not installed")
            print(errors[-1])
    
    return errors

def test_environment():
    """Test environment configuration"""
    print("\n" + "=" * 60)
    print("Testing Environment Configuration...")
    print("=" * 60)
    
    errors = []
    
    # Check for .env file
    env_path = Path(__file__).parent / '.env'
    if not env_path.exists():
        errors.append("❌ .env file not found")
        print(errors[-1])
    else:
        print("✅ .env file exists")
        
        # Check for required environment variables
        from dotenv import load_dotenv
        load_dotenv()
        
        required_vars = ['DEEPSEEK_API_KEY', 'OUTPUT_DIR']
        for var in required_vars:
            value = os.getenv(var)
            if value:
                masked_value = value[:10] + "..." if len(value) > 10 else value
                print(f"✅ {var} is set: {masked_value}")
            else:
                errors.append(f"❌ {var} not set in .env")
                print(errors[-1])
    
    # Check output directory
    output_dir = Path(os.getenv('OUTPUT_DIR', './leads_output'))
    if output_dir.exists():
        print(f"✅ Output directory exists: {output_dir}")
    else:
        print(f"⚠️ Output directory will be created: {output_dir}")
    
    return errors

def test_playwright():
    """Test Playwright installation"""
    print("\n" + "=" * 60)
    print("Testing Playwright...")
    print("=" * 60)
    
    errors = []
    
    try:
        from playwright.sync_api import sync_playwright
        print("✅ Playwright module installed")
        
        # Check if browsers are installed
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                browser.close()
                print("✅ Playwright browsers installed and working")
        except Exception as e:
            errors.append(f"❌ Playwright browsers not installed: {e}")
            print(errors[-1])
            print("💡 Run: playwright install")
    except Exception as e:
        errors.append(f"❌ Playwright: {e}")
        print(errors[-1])
    
    return errors

def test_file_structure():
    """Test file structure"""
    print("\n" + "=" * 60)
    print("Testing File Structure...")
    print("=" * 60)
    
    errors = []
    required_files = [
        'google_scraper.py',
        'alternative_scraper.py',
        'ai_processor.py',
        'csv_exporter.py',
        'advanced_search_strategies.py',
        'lead_generation_pipeline.py',
        'requirements.txt',
    ]
    
    for file in required_files:
        file_path = Path(__file__).parent / file
        if file_path.exists():
            print(f"✅ {file} exists")
        else:
            errors.append(f"❌ {file} not found")
            print(errors[-1])
    
    return errors

def main():
    """Run all tests"""
    print("\n" + "🔍" * 30)
    print("COMPREHENSIVE ERROR CHECK")
    print("🔍" * 30 + "\n")
    
    all_errors = []
    
    # Run all tests
    all_errors.extend(test_file_structure())
    all_errors.extend(test_dependencies())
    all_errors.extend(test_playwright())
    all_errors.extend(test_environment())
    all_errors.extend(test_imports())
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    if all_errors:
        print(f"\n❌ Found {len(all_errors)} error(s):\n")
        for i, error in enumerate(all_errors, 1):
            print(f"{i}. {error}")
        print("\n💡 Fix these errors to proceed with lead generation.")
    else:
        print("\n✅ All tests passed! System is ready to use.")
    
    return len(all_errors)

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
