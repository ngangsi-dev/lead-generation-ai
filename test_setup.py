"""
Quick test script to verify system setup and functionality
"""
import asyncio
import sys
import os
from pathlib import Path

# Add current directory to path
sys.path.append(str(Path(__file__).parent))

def test_imports():
    """Test if all required modules can be imported"""
    print("🧪 Testing imports...")
    try:
        from google_scraper import GoogleScraper
        print("  ✅ Google scraper module")
    except Exception as e:
        print(f"  ❌ Google scraper module: {e}")
        return False
    
    try:
        from ai_processor import AIDataProcessor
        print("  ✅ AI processor module")
    except Exception as e:
        print(f"  ❌ AI processor module: {e}")
        return False
    
    try:
        from csv_exporter import CSVExporter
        print("  ✅ CSV exporter module")
    except Exception as e:
        print(f"  ❌ CSV exporter module: {e}")
        return False
    
    try:
        from lead_generation_pipeline import LeadGenerationPipeline
        print("  ✅ Pipeline module")
    except Exception as e:
        print(f"  ❌ Pipeline module: {e}")
        return False
    
    return True

def test_dependencies():
    """Test if required dependencies are available"""
    print("\n🔍 Testing dependencies...")
    
    required_modules = [
        'playwright',
        'pandas',
        'requests',
        'dotenv'
    ]
    
    all_good = True
    for module in required_modules:
        try:
            __import__(module)
            print(f"  ✅ {module}")
        except ImportError:
            print(f"  ❌ {module} - not installed")
            all_good = False
    
    return all_good

def test_environment():
    """Test environment configuration"""
    print("\n⚙️  Testing environment...")
    
    env_file = Path('.env')
    if env_file.exists():
        print("  ✅ .env file exists")
        
        from dotenv import load_dotenv
        load_dotenv()
        
        deepseek_key = os.getenv('DEEPSEEK_API_KEY')
        if deepseek_key and deepseek_key != 'your_deepseek_api_key_here':
            print("  ✅ DeepSeek API key configured")
        else:
            print("  ⚠️  DeepSeek API key not configured (will use regex fallback)")
        
        output_dir = Path(os.getenv('OUTPUT_DIR', './leads_output'))
        output_dir.mkdir(exist_ok=True)
        print(f"  ✅ Output directory ready: {output_dir}")
        
    else:
        print("  ⚠️  .env file not found - copy from .env.example")
    
    return True

async def test_basic_functionality():
    """Test basic system functionality"""
    print("\n🚀 Testing basic functionality...")
    
    try:
        from lead_generation_pipeline import LeadGenerationPipeline
        
        # Create pipeline instance
        pipeline = LeadGenerationPipeline()
        print("  ✅ Pipeline created successfully")
        
        # Test AI processor with sample data
        sample_data = {
            "title": "John Smith - Life Coach",
            "text": "John Smith is a life coach in Toronto. Contact: john@gmail.com",
            "url": "https://example.com"
        }
        
        result = await pipeline.ai_processor.process_with_ai(sample_data)
        print(f"  ✅ AI processing test: {result.get('email', 'No email found')}")
        
        # Test CSV exporter
        test_leads = [result] if result.get('email') else []
        if test_leads:
            csv_file = pipeline.csv_exporter.export_to_csv(test_leads, "test")
            print(f"  ✅ CSV export test: {csv_file}")
        else:
            print("  ⚠️  No valid leads to test CSV export")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Functionality test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🔧 Lead Generation System - Setup Test")
    print("=" * 50)
    
    tests_passed = 0
    total_tests = 4
    
    # Test 1: Imports
    if test_imports():
        tests_passed += 1
    
    # Test 2: Dependencies
    if test_dependencies():
        tests_passed += 1
    
    # Test 3: Environment
    if test_environment():
        tests_passed += 1
    
    # Test 4: Basic functionality
    if asyncio.run(test_basic_functionality()):
        tests_passed += 1
    
    print("\n" + "=" * 50)
    print(f"🎯 Test Results: {tests_passed}/{total_tests} passed")
    
    if tests_passed == total_tests:
        print("🎉 All tests passed! System is ready to use.")
        print("\nNext steps:")
        print("1. Configure your DeepSeek API key in .env file")
        print("2. Run: python lead_generation_pipeline.py --test")
        print("3. Start scheduler: python scheduler.py")
    else:
        print("❌ Some tests failed. Please check the errors above.")
        print("\nCommon solutions:")
        print("- Run: pip install -r requirements.txt")
        print("- Run: playwright install chromium")
        print("- Copy .env.example to .env and configure")
    
    return tests_passed == total_tests

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
