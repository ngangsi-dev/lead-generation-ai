"""
Enhanced test script to verify pagination and retry improvements
"""
import asyncio
import sys
from pathlib import Path

# Add current directory to path
sys.path.append(str(Path(__file__).parent))

from lead_generation_pipeline import LeadGenerationPipeline
import json

async def test_enhanced_pipeline():
    """Test the enhanced pipeline with improved pagination and retry logic"""
    print("🧪 Testing Enhanced Lead Generation Pipeline")
    print("=" * 60)
    
    pipeline = LeadGenerationPipeline()
    
    # Test with a query that should have multiple pages
    test_query = '"life coach" AND "Canada"'
    max_pages = 3  # Test with more pages
    
    print(f"📝 Query: {test_query}")
    print(f"📄 Max pages: {max_pages}")
    print("\n🚀 Starting enhanced pipeline test...")
    
    results = await pipeline.run_full_pipeline(test_query, max_pages)
    
    print("\n" + "=" * 60)
    print("🎯 ENHANCED PIPELINE TEST RESULTS")
    print("=" * 60)
    
    # Display results
    print(f"✅ Success: {results['success']}")
    print(f"📊 Scraped results: {results['scraped_results']}")
    if 'duplicate_urls_removed' in results:
        print(f"🗑️  Duplicates removed: {results['duplicate_urls_removed']}")
    print(f"🎯 Valid leads: {results['valid_leads']}")
    print(f"🔧 Scraper(s) used: {results.get('scraper_used', 'Unknown')}")
    print(f"⏱️  Duration: {results.get('duration_minutes', 0):.1f} minutes")
    
    if results['csv_file']:
        print(f"💾 CSV file: {results['csv_file']}")
    
    if 'filtered_files' in results and results['filtered_files']:
        print("\n📁 Additional files created:")
        for file_type, filepath in results['filtered_files'].items():
            print(f"   {file_type}: {filepath}")
    
    if results['error']:
        print(f"\n❌ Error: {results['error']}")
    
    # Performance analysis
    if results['success']:
        print(f"\n📈 PERFORMANCE ANALYSIS")
        print(f"   Results per minute: {results['valid_leads'] / max(results.get('duration_minutes', 1), 0.1):.1f}")
        print(f"   Success rate: {(results['valid_leads'] / max(results['scraped_results'], 1)) * 100:.1f}%")
    
    print("=" * 60)
    return results

async def test_specific_pagination():
    """Test specific pagination functionality"""
    print("\n🔄 Testing Pagination Specifically...")
    
    from google_scraper import GoogleScraper
    from alternative_scraper import AlternativeScraper
    
    # Test Google scraper pagination
    google_scraper = GoogleScraper()
    print("📖 Testing Google pagination (if accessible)...")
    
    try:
        google_results = await google_scraper.scrape_google_search(
            '"online coach" AND "Toronto"', 
            max_pages=2
        )
        print(f"   Google results: {len(google_results)}")
    except Exception as e:
        print(f"   Google failed: {e}")
    
    # Test alternative scraper pagination
    alt_scraper = AlternativeScraper()
    print("📖 Testing Alternative engines pagination...")
    
    try:
        alt_results = await alt_scraper.scrape_multiple_engines(
            '"online coach" AND "Toronto"'
        )
        print(f"   Alternative results: {len(alt_results)}")
    except Exception as e:
        print(f"   Alternative failed: {e}")

def main():
    """Main test function"""
    try:
        # Run enhanced pipeline test
        results = asyncio.run(test_enhanced_pipeline())
        
        # Run specific pagination test
        asyncio.run(test_specific_pagination())
        
        # Save test results
        test_results_file = Path("test_results_enhanced.json")
        with open(test_results_file, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"\n📋 Test results saved to {test_results_file}")
        
        return results['success'] if results else False
        
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
        return False
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        return False

if __name__ == "__main__":
    success = main()
    print(f"\n🏁 Test completed. Success: {success}")
    input("Press Enter to exit...")
