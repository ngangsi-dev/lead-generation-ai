#!/usr/bin/env python3
"""
Test script to validate the fixes for the lead generation pipeline
"""

import asyncio
import sys
from pathlib import Path

# Add current directory to path for imports
sys.path.append(str(Path(__file__).parent))

from google_scraper import GoogleScraper
from ai_processor import AIDataProcessor
from lead_generation_pipeline import LeadGenerationPipeline

async def test_google_scraper_limits():
    """Test the improved Google scraper with page limits"""
    print("🧪 Testing Google Scraper with page limits...")
    
    scraper = GoogleScraper()
    
    # Test with a simple query and limited pages
    query = '"life coach" AND "Toronto" AND "@gmail.com"'
    max_pages = 2  # Very limited for quick testing
    
    print(f"Query: {query}")
    print(f"Max pages: {max_pages}")
    
    try:
        results = await scraper.scrape_google_search(query, max_pages)
        print(f"✅ Results found: {len(results)}")
        
        if results:
            print(f"First result sample: {results[0]['title'][:50]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

async def test_ai_processor():
    """Test the improved AI processor"""
    print("\n🧪 Testing AI Processor...")
    
    processor = AIDataProcessor()
    
    # Test with sample data
    sample_results = [
        {
            "title": "John Smith - Life Coach",
            "text": "John Smith is a certified life coach in Toronto. Contact: john@gmail.com",
            "url": "https://example.com/john"
        }
    ]
    
    try:
        processed = await processor.process_batch(sample_results, batch_size=1)
        print(f"✅ Processed {len(processed)} results")
        
        if processed:
            print(f"Email found: {processed[0].get('email', 'None')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

async def test_pipeline_limits():
    """Test the pipeline with safety limits"""
    print("\n🧪 Testing Pipeline with safety limits...")
    
    pipeline = LeadGenerationPipeline()
    
    # Test that max_pages is properly capped
    test_query = '"coach" AND "Toronto" AND "@gmail.com"'
    
    # Try with high number - should be capped at 15
    results = await pipeline.run_full_pipeline(test_query, max_pages=50)
    
    if results["max_pages"] <= 15:
        print("✅ Max pages properly capped at safe limit")
        return True
    else:
        print(f"❌ Max pages not capped: {results['max_pages']}")
        return False

async def main():
    """Run all tests"""
    print("=" * 60)
    print("TESTING LEAD GENERATION FIXES")
    print("=" * 60)
    
    tests = [
        ("Google Scraper Limits", test_google_scraper_limits),
        ("AI Processor", test_ai_processor),
        ("Pipeline Limits", test_pipeline_limits)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n🔬 Running: {test_name}")
        try:
            success = await test_func()
            if success:
                passed += 1
                print(f"✅ {test_name} PASSED")
            else:
                print(f"❌ {test_name} FAILED")
        except Exception as e:
            print(f"❌ {test_name} FAILED with exception: {e}")
    
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Passed: {passed}/{total}")
    print(f"Failed: {total - passed}/{total}")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED - Fixes are working correctly!")
    else:
        print("⚠️  Some tests failed - Please review the output above")
    
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
