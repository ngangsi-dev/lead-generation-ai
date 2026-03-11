"""
Simplified Google scraper with basic browser setup for better connectivity
"""
import asyncio
import random
import re
from typing import List, Dict
from playwright.async_api import async_playwright
import logging
from urllib.parse import urljoin, urlparse
import json

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleGoogleScraper:
    """Simplified Google scraper with basic browser setup"""
    
    def __init__(self):
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        ]
    
    async def scrape_google_search(self, query: str, max_pages: int = 2000) -> List[Dict]:
        """Main scraping function with simple browser setup"""
        logger.info(f"Starting Google search for: {query}")
        
        async with async_playwright() as p:
            # Simple browser setup - similar to working connectivity test
            browser = await p.chromium.launch(
                headless=False,  # Show browser for debugging
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-first-run",
                    "--disable-web-security"
                ]
            )
            
            context = await browser.new_context(
                user_agent=random.choice(self.user_agents),
                viewport={"width": 1366, "height": 768}
            )
            
            page = await context.new_page()
            all_results = []
            
            try:
                # Try to connect to Google
                google_urls = [
                    "https://www.google.com",
                    "https://www.google.ca", 
                    "https://google.com"
                ]
                
                navigation_success = False
                current_url = None
                
                for url in google_urls:
                    try:
                        logger.info(f"Trying to navigate to {url}...")
                        await page.goto(url, timeout=20000, wait_until="domcontentloaded")
                        await page.wait_for_timeout(random.uniform(2000, 4000))
                        navigation_success = True
                        current_url = url
                        logger.info(f"Successfully connected to {url}")
                        break
                    except Exception as e:
                        logger.warning(f"Failed to connect to {url}: {e}")
                        continue
                
                if not navigation_success:
                    logger.error("Failed to connect to any Google URL")
                    return []
                
                # Handle cookie consent if present
                try:
                    await page.wait_for_timeout(3000)
                    # Try to click accept button
                    accept_selectors = ["#L2AGLb", "button[id='L2AGLb']", "button:has-text('Accept')"]
                    for selector in accept_selectors:
                        try:
                            if await page.locator(selector).is_visible():
                                await page.locator(selector).click()
                                await page.wait_for_timeout(2000)
                                logger.info("Clicked cookie consent")
                                break
                        except Exception as e:
                            continue
                except Exception as e:
                    logger.info(f"Cookie consent handling: {e}")
                
                # Perform search
                try:
                    # Find search box
                    search_selectors = ["[name='q']", "input[title='Search']", "#APjFqb"]
                    search_box = None
                    
                    for selector in search_selectors:
                        try:
                            if await page.locator(selector).is_visible():
                                search_box = page.locator(selector)
                                break
                        except Exception as e:
                            continue
                    
                    if not search_box:
                        logger.error("Could not find search box")
                        return []
                    
                    # Type search query
                    await search_box.fill("")  # Clear first
                    await page.wait_for_timeout(500)
                    await search_box.type(query, delay=random.uniform(50, 150))
                    await page.wait_for_timeout(1000)
                    
                    # Submit search
                    await search_box.press("Enter")
                    await page.wait_for_timeout(3000)
                    
                    logger.info(f"Search submitted for: {query}")
                    
                except Exception as e:
                    logger.error(f"Failed to perform search: {e}")
                    return []
                
                # Extract results from multiple pages
                for page_num in range(1, max_pages + 1):
                    logger.info(f"Scraping page {page_num}")
                    
                    try:
                        # Wait for results to load
                        await page.wait_for_timeout(3000)
                        
                        # Extract results from current page
                        page_results = await self.extract_search_results(page)
                        logger.info(f"Found {len(page_results)} results on page {page_num}")
                        
                        all_results.extend(page_results)
                        
                        # Try to go to next page
                        if page_num < max_pages:
                            if not await self.navigate_to_next_page(page):
                                logger.info(f"No more pages available. Stopped at page {page_num}")
                                break
                            await page.wait_for_timeout(3000)
                        
                    except Exception as e:
                        logger.error(f"Error on page {page_num}: {e}")
                        break
                
                logger.info(f"Total results collected: {len(all_results)}")
                return all_results
                
            except Exception as e:
                logger.error(f"Scraping failed: {e}")
                return []
            
            finally:
                await browser.close()
    
    async def extract_search_results(self, page) -> List[Dict]:
        """Extract search results from current page"""
        results = []
        
        try:
            # Wait for search results to load
            await page.wait_for_selector("div[id='search']", timeout=10000)
            
            # Find all search result containers
            result_containers = await page.locator("div.g, div[data-sokoban-container], .MjjYud").all()
            
            for container in result_containers:
                try:
                    result_data = {}
                    
                    # Extract title and link
                    title_element = container.locator("h3").first
                    if await title_element.count() > 0:
                        result_data['title'] = await title_element.inner_text()
                        
                        # Get the link
                        link_element = container.locator("a").first
                        if await link_element.count() > 0:
                            result_data['url'] = await link_element.get_attribute('href')
                    
                    # Extract description/snippet
                    snippet_selectors = [
                        ".VwiC3b", ".s3v9rd", ".st", "[data-content-feature='1']",
                        ".IsZvec", "[jscontroller='SC7lYd']"
                    ]
                    
                    for selector in snippet_selectors:
                        snippet_element = container.locator(selector).first
                        if await snippet_element.count() > 0:
                            try:
                                result_data['description'] = await snippet_element.inner_text()
                                break
                            except Exception as e:
                                continue
                    
                    # Only add if we have at least title and URL
                    if 'title' in result_data and 'url' in result_data:
                        # Extract any visible contact info from description
                        description = result_data.get('description', '')
                        
                        # Look for emails
                        emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', description)
                        if emails:
                            result_data['emails'] = emails
                        
                        # Look for phone numbers
                        phones = re.findall(r'(\+?1[-.\s]?)?(\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})', description)
                        if phones:
                            result_data['phones'] = [f"{p[0]}{p[1]}" for p in phones]
                        
                        results.append(result_data)
                        
                except Exception as e:
                    logger.debug(f"Error extracting result: {e}")
                    continue
            
            return results
            
        except Exception as e:
            logger.error(f"Error extracting search results: {e}")
            return []
    
    async def navigate_to_next_page(self, page) -> bool:
        """Navigate to next page of search results"""
        try:
            # Multiple selectors for "Next" button
            next_selectors = [
                "#pnnext",
                "a[id='pnnext']",
                "a[aria-label='Next page']",
                "a:has-text('Next')",
                "a[href*='start=']"
            ]
            
            for selector in next_selectors:
                try:
                    next_element = page.locator(selector).first
                    if await next_element.count() > 0 and await next_element.is_visible():
                        # Check if it's clickable (not disabled)
                        is_enabled = await next_element.get_attribute('href')
                        if is_enabled:
                            logger.info(f"Clicking next page with selector: {selector}")
                            await next_element.click()
                            await page.wait_for_timeout(2000)
                            return True
                except Exception as e:
                    logger.debug(f"Failed to click next with {selector}: {e}")
                    continue
            
            logger.info("No next page button found or clickable")
            return False
            
        except Exception as e:
            logger.error(f"Error navigating to next page: {e}")
            return False

# Test function
async def test_simple_scraper():
    """Test the simplified scraper"""
    scraper = SimpleGoogleScraper()
    
    # Test query
    query = '"online coach" AND ("Canada" OR "Toronto") AND ("@gmail.com" OR "@yahoo.com" OR "@outlook.com")'
    
    print(f"🔍 Testing simple scraper with query: {query}")
    results = await scraper.scrape_google_search(query, max_pages=3)
    
    print(f"\n📊 Results Summary:")
    print(f"Total results: {len(results)}")
    
    # Show first few results
    for i, result in enumerate(results[:5]):
        print(f"\nResult {i+1}:")
        print(f"Title: {result.get('title', 'N/A')}")
        print(f"URL: {result.get('url', 'N/A')}")
        if 'emails' in result:
            print(f"Emails: {result['emails']}")
        if 'phones' in result:
            print(f"Phones: {result['phones']}")
        print(f"Description: {result.get('description', 'N/A')[:100]}...")
    
    return results

if __name__ == "__main__":
    asyncio.run(test_simple_scraper())
