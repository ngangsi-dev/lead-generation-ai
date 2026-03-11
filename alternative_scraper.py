import asyncio
import random
import json
import re
from typing import List, Dict, Optional
from playwright.async_api import async_playwright, Page, BrowserContext
from loguru import logger
import numpy as np


class AlternativeScraper:
    """Alternative scraper using DuckDuckGo and other search engines"""
    
    def __init__(self):
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        ]
    
    async def scrape_duckduckgo(self, query: str, max_pages: int = 5) -> List[Dict]:
        """Scrape DuckDuckGo search results"""
        logger.info(f"Starting DuckDuckGo search for: {query}")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=False,  # Set to True for production
                args=["--disable-blink-features=AutomationControlled"]
            )
            
            context = await browser.new_context(
                user_agent=random.choice(self.user_agents),
                viewport={"width": 1366, "height": 768}
            )
            
            page = await context.new_page()
            all_results = []
            
            try:
                # Navigate to DuckDuckGo
                await page.goto("https://duckduckgo.com", timeout=30000)
                await page.wait_for_timeout(random.uniform(2000, 4000))
                
                # Perform search
                await page.fill("input[name='q']", query)
                await page.keyboard.press("Enter")
                await page.wait_for_timeout(random.uniform(3000, 5000))
                
                page_count = 0
                consecutive_failures = 0
                max_consecutive_failures = 3
                
                while page_count < max_pages and consecutive_failures < max_consecutive_failures:
                    try:
                        # Extract results with retry logic
                        results = await self.extract_duckduckgo_results_with_retry(page, max_retries=3)
                        
                        if results:
                            all_results.extend(results)
                            consecutive_failures = 0
                            logger.info(f"✅ Extracted {len(results)} results from page {page_count + 1}")
                        else:
                            consecutive_failures += 1
                            logger.warning(f"⚠️ No results on page {page_count + 1} (failure {consecutive_failures}/{max_consecutive_failures})")
                        
                        # Try to go to next page with retry
                        if page_count + 1 < max_pages:
                            next_success = await self.navigate_duckduckgo_next_page_with_retry(page, max_retries=3)
                            if not next_success:
                                logger.info("🔚 No more pages available in DuckDuckGo")
                                break
                        
                        page_count += 1
                        
                        # Adaptive delays
                        if consecutive_failures > 0:
                            delay = random.uniform(10000, 20000)
                            logger.info(f"😴 Adaptive delay due to issues: {delay/1000:.1f}s")
                        else:
                            delay = random.uniform(3000, 5000)
                        
                        await page.wait_for_timeout(delay)
                        
                    except Exception as e:
                        consecutive_failures += 1
                        logger.error(f"❌ Error on DuckDuckGo page {page_count + 1}: {e}")
                        
                        if consecutive_failures >= max_consecutive_failures:
                            logger.error(f"💥 Too many consecutive failures in DuckDuckGo, stopping")
                            break
                        
                        # Wait before retry
                        retry_delay = 60000 + random.uniform(0, 30000)  # 1-1.5 minutes
                        logger.info(f"⏳ Waiting {retry_delay/1000:.1f}s before DuckDuckGo retry...")
                        await page.wait_for_timeout(retry_delay)
                
            except Exception as e:
                logger.error(f"DuckDuckGo scraping error: {e}")
            finally:
                await browser.close()
        
        logger.info(f"Total DuckDuckGo results: {len(all_results)}")
        return all_results
    
    async def extract_duckduckgo_results(self, page: Page) -> List[Dict]:
        """Extract search results from DuckDuckGo page"""
        results = []
        
        try:
            # Wait for results to load
            await page.wait_for_selector("article[data-testid='result']", timeout=10000)
            
            # Get all result elements
            result_elements = await page.query_selector_all("article[data-testid='result']")
            
            for element in result_elements:
                try:
                    # Extract title
                    title_element = await element.query_selector("h2 a")
                    title = await title_element.inner_text() if title_element else ""
                    
                    # Extract URL
                    url = await title_element.get_attribute("href") if title_element else ""
                    
                    # Extract snippet/description
                    snippet_element = await element.query_selector("[data-result='snippet']")
                    snippet = await snippet_element.inner_text() if snippet_element else ""
                    
                    # Combine title and snippet for full text
                    full_text = f"{title}\n{snippet}".strip()
                    
                    if full_text and url:
                        results.append({
                            "title": title.strip(),
                            "text": full_text,
                            "url": url.strip(),
                            "source": "duckduckgo",
                            "timestamp": asyncio.get_event_loop().time()
                        })
                        
                except Exception as e:
                    logger.warning(f"Error extracting DuckDuckGo result: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Error waiting for DuckDuckGo results: {e}")
        
        return results
    
    async def extract_duckduckgo_results_with_retry(self, page: Page, max_retries: int = 3) -> List[Dict]:
        """Extract DuckDuckGo results with retry logic"""
        for attempt in range(max_retries):
            try:
                results = await self.extract_duckduckgo_results(page)
                if results:
                    return results
                elif attempt < max_retries - 1:
                    logger.warning(f"🔄 No DuckDuckGo results, retrying... (attempt {attempt + 1}/{max_retries})")
                    await page.wait_for_timeout(random.uniform(3000, 7000))
            except Exception as e:
                logger.warning(f"🔄 DuckDuckGo extraction attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    await page.wait_for_timeout(random.uniform(3000, 7000))
        return []
    
    async def navigate_duckduckgo_next_page_with_retry(self, page: Page, max_retries: int = 3) -> bool:
        """Navigate to next DuckDuckGo page with retry logic"""
        for attempt in range(max_retries):
            try:
                # Try multiple selectors for DuckDuckGo next page
                next_selectors = [
                    "a.result__more",
                    "form.search__more button",
                    ".search__more",
                    "[aria-label*='More']"
                ]
                
                next_button = None
                for selector in next_selectors:
                    next_button = await page.query_selector(selector)
                    if next_button:
                        logger.debug(f"Found DuckDuckGo next button: {selector}")
                        break
                
                if not next_button:
                    return False
                
                await next_button.click()
                await page.wait_for_timeout(random.uniform(3000, 5000))
                
                # Verify more results loaded
                try:
                    await page.wait_for_selector("article[data-testid='result']", timeout=10000)
                    return True
                except Exception as e:
                    if attempt < max_retries - 1:
                        logger.warning(f"🔄 DuckDuckGo page load unclear, retrying...")
                        await page.wait_for_timeout(random.uniform(3000, 7000))
                    continue
                    
            except Exception as e:
                logger.warning(f"🔄 DuckDuckGo navigation attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    await page.wait_for_timeout(random.uniform(3000, 7000))
        
        return False
    
    async def scrape_bing(self, query: str, max_pages: int = 3) -> List[Dict]:
        """Scrape Bing search results as another alternative"""
        logger.info(f"Starting Bing search for: {query}")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=False,
                args=["--disable-blink-features=AutomationControlled"]
            )
            
            context = await browser.new_context(
                user_agent=random.choice(self.user_agents),
                viewport={"width": 1366, "height": 768}
            )
            
            page = await context.new_page()
            all_results = []
            
            try:
                # Navigate to Bing
                await page.goto("https://www.bing.com", timeout=30000)
                await page.wait_for_timeout(random.uniform(2000, 4000))
                
                # Perform search
                await page.fill("input[name='q']", query)
                await page.keyboard.press("Enter")
                await page.wait_for_timeout(random.uniform(3000, 5000))
                
                page_count = 0
                while page_count < max_pages:
                    # Extract results
                    results = await self.extract_bing_results(page)
                    all_results.extend(results)
                    
                    logger.info(f"Extracted {len(results)} results from Bing page {page_count + 1}")
                    
                    # Try to go to next page
                    try:
                        next_button = await page.query_selector("a[aria-label='Next page']")
                        if next_button:
                            await next_button.click()
                            await page.wait_for_timeout(random.uniform(3000, 5000))
                            page_count += 1
                        else:
                            break
                    except Exception as e:
                        break
                
            except Exception as e:
                logger.error(f"Bing scraping error: {e}")
            finally:
                await browser.close()
        
        logger.info(f"Total Bing results: {len(all_results)}")
        return all_results
    
    async def extract_bing_results(self, page: Page) -> List[Dict]:
        """Extract search results from Bing page"""
        results = []
        
        try:
            # Wait for results to load
            await page.wait_for_selector(".b_algo", timeout=10000)
            
            # Get all result elements
            result_elements = await page.query_selector_all(".b_algo")
            
            for element in result_elements:
                try:
                    # Extract title
                    title_element = await element.query_selector("h2 a")
                    title = await title_element.inner_text() if title_element else ""
                    
                    # Extract URL
                    url = await title_element.get_attribute("href") if title_element else ""
                    
                    # Extract snippet
                    snippet_element = await element.query_selector(".b_caption p")
                    snippet = await snippet_element.inner_text() if snippet_element else ""
                    
                    # Combine title and snippet
                    full_text = f"{title}\n{snippet}".strip()
                    
                    if full_text and url:
                        results.append({
                            "title": title.strip(),
                            "text": full_text,
                            "url": url.strip(),
                            "source": "bing",
                            "timestamp": asyncio.get_event_loop().time()
                        })
                        
                except Exception as e:
                    logger.warning(f"Error extracting Bing result: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Error waiting for Bing results: {e}")
        
        return results
    
    async def scrape_multiple_engines(self, query: str) -> List[Dict]:
        """Scrape from multiple search engines and combine results"""
        all_results = []
        
        # Try DuckDuckGo first
        try:
            ddg_results = await self.scrape_duckduckgo(query, max_pages=3)
            all_results.extend(ddg_results)
        except Exception as e:
            logger.error(f"DuckDuckGo failed: {e}")
        
        # Try Bing as backup
        try:
            bing_results = await self.scrape_bing(query, max_pages=2)
            all_results.extend(bing_results)
        except Exception as e:
            logger.error(f"Bing failed: {e}")
        
        # Remove duplicates based on URL
        seen_urls = set()
        unique_results = []
        for result in all_results:
            url = result.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(result)
        
        logger.info(f"Combined results from all engines: {len(unique_results)} unique results")
        return unique_results


# Test function
async def test_alternative_scraper():
    scraper = AlternativeScraper()
    query = '"life coach" AND "Toronto" AND "@gmail.com"'
    
    results = await scraper.scrape_multiple_engines(query)
    
    print(f"\nFound {len(results)} results:")
    for i, result in enumerate(results[:3]):  # Show first 3
        print(f"\n{i+1}. {result['title']}")
        print(f"   Source: {result['source']}")
        print(f"   URL: {result['url']}")
        print(f"   Text: {result['text'][:100]}...")


if __name__ == "__main__":
    asyncio.run(test_alternative_scraper())
