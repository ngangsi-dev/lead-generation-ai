"""
Simple test script to debug Google connectivity issues
"""
import asyncio
import sys
from pathlib import Path

# Add current directory to path
sys.path.append(str(Path(__file__).parent))

from playwright.async_api import async_playwright
import random

async def test_google_connection():
    """Test basic Google connectivity"""
    print("🔍 Testing Google connectivity...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,  # Show browser for debugging
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-first-run",
                "--disable-web-security"
            ]
        )
        
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            viewport={"width": 1366, "height": 768}
        )
        
        page = await context.new_page()
        
        # Test different Google URLs
        test_urls = [
            "https://www.google.com",
            "https://www.google.ca",
            "https://google.com",
            "https://www.bing.com",  # Alternative for testing
            "https://httpbin.org/get"  # Simple HTTP test
        ]
        
        for url in test_urls:
            try:
                print(f"  Testing {url}...")
                await page.goto(url, timeout=20000, wait_until="domcontentloaded")
                title = await page.title()
                print(f"  ✅ {url} - Success! Title: {title[:50]}...")
                
                # If this is Google, try to find search box
                if "google" in url.lower():
                    search_selectors = [
                        "[name='q']",
                        "#APjFqb", 
                        "input[type='search']",
                        "textarea[name='q']"
                    ]
                    
                    for selector in search_selectors:
                        element = await page.query_selector(selector)
                        if element:
                            print(f"  ✅ Found search box with selector: {selector}")
                            break
                    else:
                        print(f"  ⚠️  No search box found")
                
                await page.wait_for_timeout(2000)
                
            except Exception as e:
                print(f"  ❌ {url} - Failed: {e}")
        
        await browser.close()
        print("\n🎯 Connection test completed!")

async def test_simple_search():
    """Test a simple search"""
    print("\n🔍 Testing simple search...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()
        
        try:
            # Try DuckDuckGo as an alternative
            print("  Testing DuckDuckGo search...")
            await page.goto("https://duckduckgo.com", timeout=20000)
            
            # Type search query
            await page.fill("input[name='q']", "test search")
            await page.keyboard.press("Enter")
            await page.wait_for_timeout(3000)
            
            # Check for results
            results = await page.query_selector_all(".result")
            print(f"  ✅ Found {len(results)} search results on DuckDuckGo")
            
        except Exception as e:
            print(f"  ❌ DuckDuckGo test failed: {e}")
        
        await browser.close()

if __name__ == "__main__":
    print("🧪 Lead Generation - Connectivity Test")
    print("=" * 50)
    
    try:
        asyncio.run(test_google_connection())
        asyncio.run(test_simple_search())
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
    
    print("\n" + "=" * 50)
    print("Test completed! Check the results above.")
    input("Press Enter to exit...")
