import asyncio
import random
import json
import re
from typing import List, Dict, Optional
from playwright.async_api import async_playwright, Page, BrowserContext
from loguru import logger
import numpy as np
from datetime import datetime
from caching_system import CachingSystem
from smart_rate_limiter import SmartRateLimiter
import os


class HumanBehaviorSimulator:
    """Simulates human-like browser interactions to avoid bot detection"""
    
    @staticmethod
    async def human_type(page: Page, selector: str, text: str):
        """Types text with human-like delays and errors"""
        element = await page.query_selector(selector)
        if not element:
            return False
            
        await element.click()
        await page.wait_for_timeout(random.uniform(300, 800))
        
        for i, char in enumerate(text):
            # Occasionally make typos
            if random.random() < 0.02 and i > 0:  # 2% chance of typo
                wrong_char = random.choice('abcdefghijklmnopqrstuvwxyz')
                await element.type(wrong_char, delay=random.uniform(80, 150))
                await page.wait_for_timeout(random.uniform(100, 300))
                await page.keyboard.press('Backspace')
                await page.wait_for_timeout(random.uniform(50, 150))
            
            await element.type(char, delay=random.uniform(80, 200))
            
            # Random micro-pauses during typing
            if random.random() < 0.1:  # 10% chance
                await page.wait_for_timeout(random.uniform(200, 500))
        
        return True
    
    @staticmethod
    async def human_scroll(page: Page, direction: str = "down"):
        """Scrolls the page with human-like patterns"""
        viewport_height = await page.evaluate("() => window.innerHeight")
        
        if direction == "down":
            scroll_distance = random.uniform(viewport_height * 0.3, viewport_height * 0.8)
        else:
            scroll_distance = -random.uniform(viewport_height * 0.3, viewport_height * 0.8)
        
        # Scroll in chunks for realism
        chunks = random.randint(3, 7)
        chunk_size = scroll_distance / chunks
        
        for _ in range(chunks):
            await page.evaluate(f"window.scrollBy(0, {chunk_size})")
            await page.wait_for_timeout(random.uniform(50, 200))
    
    @staticmethod
    async def human_mouse_move(page: Page, x: float, y: float):
        """Moves mouse with Bézier curve trajectory"""
        current_pos = await page.evaluate("""() => {
            return {x: window.mouseX || 0, y: window.mouseY || 0};
        }""")
        
        start_x = current_pos.get('x', 0)
        start_y = current_pos.get('y', 0)
        
        # Generate Bézier curve points
        steps = random.randint(20, 40)
        control1_x = start_x + random.uniform(-100, 100)
        control1_y = start_y + random.uniform(-100, 100)
        control2_x = x + random.uniform(-50, 50)
        control2_y = y + random.uniform(-50, 50)
        
        for i in range(steps):
            t = i / (steps - 1)
            # Cubic Bézier formula
            bezier_x = (1-t)**3 * start_x + 3*(1-t)**2*t * control1_x + 3*(1-t)*t**2 * control2_x + t**3 * x
            bezier_y = (1-t)**3 * start_y + 3*(1-t)**2*t * control1_y + 3*(1-t)*t**2 * control2_y + t**3 * y
            
            await page.mouse.move(bezier_x, bezier_y)
            await page.wait_for_timeout(random.uniform(10, 30))


class GoogleScraper:
    """Handles Google search scraping with anti-detection measures and smart caching"""
    
    def __init__(self, use_proxy: bool = False, proxy_config: Dict = None, cache_enabled: bool = True, cache_ttl_hours: int = 24):
        self.use_proxy = use_proxy
        self.proxy_config = proxy_config
        self.behavior = HumanBehaviorSimulator()
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/119.0"
        ]
        
        # Initialize caching system
        self.cache_enabled = cache_enabled
        if cache_enabled:
            cache_dir = os.getenv('CACHE_DIR', './cache')
            self.cache = CachingSystem(cache_dir=cache_dir, default_ttl_hours=cache_ttl_hours)
            logger.info(f"💾 Smart caching enabled (TTL: {cache_ttl_hours}h)")
        else:
            self.cache = None
            logger.info("⚠️  Caching disabled - all data will be freshly scraped")
        
        # Initialize rate limiter
        scraper_rate_limit = int(os.getenv('SCRAPER_RATE_LIMIT', '30'))
        self.rate_limiter = SmartRateLimiter(requests_per_minute=scraper_rate_limit)
        logger.info(f"⏱️  Rate limiter enabled: {scraper_rate_limit} requests/min")
    
    async def setup_stealth_context(self, playwright) -> BrowserContext:
        """Sets up a browser context with simplified setup for better connectivity"""
        browser = await playwright.chromium.launch(
            headless=False,  # Set to True for production, False for debugging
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
        
        return context
    
    async def handle_captcha(self, page: Page, max_retries: int = 3) -> bool:
        """Enhanced CAPTCHA handling with manual solving and retries"""
        captcha_selectors = [
            "#captcha-form",
            ".g-recaptcha",
            "[data-callback*='captcha']",
            ".captcha-container",
            "iframe[src*='recaptcha']",
            "[src*='captcha']",
            ".captcha",
            "#recaptcha"
        ]
        
        # Check if CAPTCHA is present
        captcha_detected = False
        for selector in captcha_selectors:
            if await page.query_selector(selector):
                captcha_detected = True
                logger.warning(f"🚨 CAPTCHA detected using selector: {selector}")
                break
        
        if not captcha_detected:
            return True  # No CAPTCHA, continue normally
        
        logger.warning("="*60)
        logger.warning("🔒 CAPTCHA DETECTED - MANUAL INTERVENTION REQUIRED")
        logger.warning("="*60)
        logger.warning("📋 Instructions:")
        logger.warning("   1. Check the browser window that opened")
        logger.warning("   2. Solve the CAPTCHA manually")
        logger.warning("   3. Wait for the system to continue automatically")
        logger.warning("   4. DO NOT close the browser window")
        logger.warning("="*60)
        
        # Try multiple times to give user chances to solve
        for attempt in range(1, max_retries + 1):
            logger.warning(f"🔄 CAPTCHA Attempt {attempt}/{max_retries}")
            logger.warning(f"⏱️  Waiting 60 seconds for manual CAPTCHA resolution...")
            
            # Wait 60 seconds for manual solving
            await page.wait_for_timeout(60000)
            
            # Check if CAPTCHA was solved by looking for search results
            try:
                logger.info("🔍 Checking if CAPTCHA was resolved...")
                
                # Try to find search results or search box (indicates success)
                success_indicators = [
                    "#search",           # Search results container
                    "[name='q']",        # Search box
                    "#searchform",       # Search form
                    ".g",               # Individual search results
                    "#res"              # Results container
                ]
                
                for indicator in success_indicators:
                    if await page.query_selector(indicator):
                        logger.info(f"✅ Success! Found {indicator} - CAPTCHA appears to be resolved")
                        logger.warning("="*60)
                        logger.warning("🎉 CAPTCHA RESOLVED SUCCESSFULLY!")
                        logger.warning("🔄 Continuing with lead generation...")
                        logger.warning("="*60)
                        return True
                
                # Double-check by trying to wait for search results
                await page.wait_for_selector("#search", timeout=5000)
                logger.info("✅ Search results confirmed - CAPTCHA resolved!")
                return True
                
            except Exception as e:
                logger.debug(f"Search results check failed: {e}")
                
                # Check if CAPTCHA is still present
                captcha_still_present = False
                for selector in captcha_selectors:
                    if await page.query_selector(selector):
                        captcha_still_present = True
                        break
                
                if captcha_still_present:
                    if attempt < max_retries:
                        logger.warning(f"❌ CAPTCHA still present. Attempt {attempt} failed.")
                        logger.warning(f"🔄 Retrying... {max_retries - attempt} attempts remaining")
                        logger.warning("💡 Please try solving the CAPTCHA again")
                    else:
                        logger.error(f"❌ CAPTCHA not resolved after {max_retries} attempts")
                else:
                    # CAPTCHA might be gone but search results not loaded yet
                    logger.info("🔍 CAPTCHA appears to be gone, waiting for page to load...")
                    await page.wait_for_timeout(10000)  # Wait 10 more seconds
                    
                    # Final check for search results
                    try:
                        await page.wait_for_selector("#search", timeout=30000)
                        logger.info("✅ Search results found after extended wait!")
                        return True
                    except Exception as e:
                        if attempt < max_retries:
                            logger.warning("⚠️  Page seems to be loading, trying again...")
                        continue
        
        # If we get here, all retry attempts failed
        logger.error("="*60)
        logger.error("❌ CAPTCHA RESOLUTION FAILED")
        logger.error(f"❌ Could not resolve CAPTCHA after {max_retries} attempts")
        logger.error("💡 You can:")
        logger.error("   1. Try running the script again later")
        logger.error("   2. Use a different search query")
        logger.error("   3. Check your internet connection")
        logger.error("="*60)
        return False
    
    async def extract_search_results(self, page: Page) -> List[Dict]:
        """Extracts search results from the current page"""
        results = []
        
        # Wait for search results to load
        await page.wait_for_selector("#search", state="attached", timeout=120000)
        await page.wait_for_timeout(random.uniform(2000, 4000))
        
        # Extract result containers
        result_selectors = [
            "div.g",
            "div[data-ved]",
            ".tF2Cxc"
        ]
        
        result_elements = []
        for selector in result_selectors:
            elements = await page.query_selector_all(selector)
            if elements:
                result_elements = elements
                break
        
        logger.info(f"Found {len(result_elements)} result elements")
        
        for element in result_elements:
            try:
                # Extract text content
                text_content = await element.inner_text()
                
                # Extract link
                link_element = await element.query_selector("a")
                href = ""
                if link_element:
                    href = await link_element.get_attribute("href") or ""
                
                # Extract title
                title_element = await element.query_selector("h3")
                title = ""
                if title_element:
                    title = await title_element.inner_text()
                
                # Only add if we have meaningful content
                if text_content and len(text_content.strip()) > 10:
                    results.append({
                        "title": title.strip(),
                        "text": text_content.strip(),
                        "url": href.strip(),
                        "timestamp": asyncio.get_event_loop().time()
                    })
                    
            except Exception as e:
                logger.warning(f"Error extracting result: {e}")
                continue
        
        return results
    
    async def extract_search_results_with_retry(self, page: Page, max_retries: int = 3) -> List[Dict]:
        """Extract search results with retry logic"""
        for attempt in range(max_retries):
            try:
                results = await self.extract_search_results(page)
                if results:
                    return results
                elif attempt < max_retries - 1:
                    logger.warning(f"🔄 No results found, retrying... (attempt {attempt + 1}/{max_retries})")
                    await page.wait_for_timeout(random.uniform(3000, 7000))
                    # Try refreshing the page content
                    await page.keyboard.press("F5")
                    await page.wait_for_timeout(random.uniform(5000, 10000))
            except Exception as e:
                logger.warning(f"🔄 Extraction attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    await page.wait_for_timeout(random.uniform(5000, 10000))
        
        return []
    
    async def navigate_to_next_page_with_retry(self, page: Page, max_retries: int = 3) -> bool:
        """Navigate to next page with retry logic"""
        for attempt in range(max_retries):
            try:
                # Try multiple next page selectors
                next_selectors = [
                    "#pnnext",
                    "a[aria-label='Next page']",
                    "a[id='pnnext']",
                    "td.b:last-child a",
                    "a:has-text('Next')"
                ]
                
                next_button = None
                for selector in next_selectors:
                    next_button = await page.query_selector(selector)
                    if next_button:
                        logger.debug(f"Found next button with selector: {selector}")
                        break
                
                if not next_button:
                    return False
                
                # Check if button is clickable
                is_enabled = await next_button.is_enabled()
                if not is_enabled:
                    logger.info("Next button is disabled")
                    return False
                
                # Human-like navigation to next page
                box = await next_button.bounding_box()
                if box:
                    click_x = box["x"] + random.uniform(5, box["width"] - 5)
                    click_y = box["y"] + random.uniform(5, box["height"] - 5)
                    await self.behavior.human_mouse_move(page, click_x, click_y)
                    await page.wait_for_timeout(random.uniform(500, 1500))
                    
                    # Click and wait for navigation
                    await next_button.click()
                    
                    # Wait for page to change
                    await page.wait_for_timeout(random.uniform(3000, 6000))
                    
                    # Verify page changed by checking URL or content
                    try:
                        await page.wait_for_selector("#search", state="attached", timeout=120000)
                        logger.info("✅ Successfully navigated to next page")
                        return True
                    except Exception as e:
                        if attempt < max_retries - 1:
                            logger.warning(f"🔄 Page navigation unclear, retrying... (attempt {attempt + 1}/{max_retries})")
                            await page.wait_for_timeout(random.uniform(5000, 10000))
                        continue
                
            except Exception as e:
                logger.warning(f"🔄 Navigation attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    await page.wait_for_timeout(random.uniform(5000, 10000))
        
        return False
    
    async def try_alternative_next_page_methods(self, page: Page) -> bool:
        """Try alternative methods to get to next page - FOR EXHAUSTIVE SEARCH"""
        try:
            # Get current page number for logging purposes only
            current_page = await self.get_current_page_number(page)
            logger.info(f"🔧 Trying alternative navigation from page {current_page}")
            
            # Method 1: Try URL manipulation
            current_url = page.url
            if "start=" in current_url:
                # Extract current start parameter
                import re
                match = re.search(r'start=(\d+)', current_url)
                if match:
                    current_start = int(match.group(1))
                    next_start = current_start + 10
                    next_url = re.sub(r'start=\d+', f'start={next_start}', current_url)
                    
                    logger.info(f"🔗 Trying URL navigation: start={next_start}")
                    
                    # Check if the page actually loads new content
                    old_content = await page.content()
                    await page.goto(next_url, timeout=60000)
                    await page.wait_for_timeout(random.uniform(3000, 6000))
                    
                    # Verify page changed
                    new_content = await page.content()
                    if new_content != old_content:
                        # Check if we have search results
                        try:
                            await page.wait_for_selector("#search", timeout=10000)
                            logger.info(f"✅ Alternative navigation successful to page {current_page + 1}")
                            return True
                        except Exception as e:
                            logger.warning("URL navigation succeeded but no search results found - likely end of results")
                            return False
                    else:
                        logger.warning("URL navigation failed - same content returned")
                        return False
            else:
                # Add start parameter for first alternative attempt
                separator = "&" if "?" in current_url else "?"
                next_url = f"{current_url}{separator}start=10"
                logger.info(f"🔗 Adding start parameter: {next_url}")
                
                old_content = await page.content()
                await page.goto(next_url, timeout=60000)
                await page.wait_for_timeout(random.uniform(3000, 6000))
                
                new_content = await page.content()
                if new_content != old_content:
                    try:
                        await page.wait_for_selector("#search", timeout=10000)
                        logger.info("✅ Alternative navigation successful (added start parameter)")
                        return True
                    except Exception as e:
                        logger.warning("Navigation succeeded but no search results found")
                        return False
            
        except Exception as e:
            logger.warning(f"Alternative navigation method failed: {e}")
        
        return False
    
    async def has_more_results(self, page: Page) -> bool:
        """Check if there are more search result pages available"""
        try:
            # Check for "Next" button availability
            next_selectors = [
                "#pnnext",
                "a[aria-label='Next page']",
                "a[id='pnnext']",
                "td.b:last-child a",
                "a:has-text('Next')"
            ]
            
            for selector in next_selectors:
                next_button = await page.query_selector(selector)
                if next_button:
                    is_enabled = await next_button.is_enabled()
                    is_visible = await next_button.is_visible()
                    if is_enabled and is_visible:
                        return True
            
            # Check for end-of-results indicators
            end_indicators = [
                "No more results",
                "did not match any documents",
                "Your search did not match",
                "Try different keywords"
            ]
            
            page_content = await page.content()
            for indicator in end_indicators:
                if indicator.lower() in page_content.lower():
                    logger.info(f"End of results detected: {indicator}")
                    return False
            
            return False
            
        except Exception as e:
            logger.warning(f"Error checking for more results: {e}")
            return False

    async def get_page_text_content(self, page: Page) -> str:
        """Extract all text content from the current page for batch processing"""
        try:
            # Get the main search results container
            search_container = await page.query_selector("#search")
            if search_container:
                return await search_container.inner_text()
            else:
                # Fallback to body content
                return await page.inner_text("body")
        except Exception as e:
            logger.warning(f"Error extracting page content: {e}")
            return ""

    async def get_current_page_number(self, page: Page) -> int:
        """Extract current page number from URL or page indicators"""
        try:
            current_url = page.url
            if "start=" in current_url:
                import re
                match = re.search(r'start=(\d+)', current_url)
                if match:
                    start_value = int(match.group(1))
                    return (start_value // 10) + 1
            return 1
        except Exception as e:
            return 1

    async def scrape_google_search(self, query: str, max_pages: int = 10) -> List[Dict]:
        """Main scraping function with COMPLETE exhaustive search - returns results grouped by page"""
        logger.info(f"Starting COMPLETE Google search for: {query}")
        logger.info(f"🎯 EXHAUSTIVE MODE: Will scrape ALL available pages until no more results")
        logger.info(f"📄 PAGE-BASED PROCESSING: Results will be grouped by page for efficient API calls")
        
        # Check if caching is enabled
        if self.cache_enabled and self.cache:
            logger.info("💾 Checking cache for existing results...")
            cached_pages = self._get_cached_pages(query, max_pages)
            
            if cached_pages:
                cache_hit_count = len(cached_pages)
                total_cached_results = sum(len(p.get('results', [])) for p in cached_pages)
                logger.info(f"✅ Cache HIT: Found {cache_hit_count} cached pages with {total_cached_results} results")
                logger.info(f"💰 COST SAVINGS: Skipped scraping {cache_hit_count} pages!")
                return cached_pages
            else:
                logger.info("❌ Cache MISS: No cached results found, will scrape fresh data")
        
        async with async_playwright() as p:
            context = await self.setup_stealth_context(p)
            page = await context.new_page()
            
            all_pages_data = []  # Store results grouped by page
            
            try:
                # Try multiple Google URLs if one fails
                google_urls = [
                    "https://www.google.com",
                    "https://www.google.ca", 
                    "https://google.com",
                    "https://www.google.com/ncr"
                ]
                
                navigation_success = False
                for url in google_urls:
                    try:
                        logger.info(f"Trying to navigate to {url}...")
                        await page.goto(url, timeout=120000, wait_until="domcontentloaded")
                        await page.wait_for_timeout(random.uniform(2000, 4000))
                        navigation_success = True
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
                    # Wait a bit for page to load completely
                    await page.wait_for_timeout(3000)
                    
                    # Try multiple cookie consent selectors
                    cookie_selectors = [
                        "#L2AGLb",           # Accept all button
                        "button[id='L2AGLb']",
                        "[aria-label*='Accept']",
                        "[aria-label*='I agree']",
                        "button:has-text('Accept')",
                        "button:has-text('I agree')",
                        "button:has-text('Accept all')"
                    ]
                    
                    for selector in cookie_selectors:
                        try:
                            cookie_button = await page.query_selector(selector)
                            if cookie_button:
                                logger.info(f"Found cookie consent button: {selector}")
                                await cookie_button.click()
                                await page.wait_for_timeout(2000)
                                break
                        except Exception as e:
                            continue
                            
                except Exception as e:
                    logger.info(f"Cookie consent handling: {e}")
                
                # Find search box with multiple selectors
                search_selectors = [
                    "[name='q']",
                    "#APjFqb",
                    "input[type='search']",
                    "textarea[name='q']",
                    "[aria-label*='Search']"
                ]
                
                search_success = False
                for selector in search_selectors:
                    try:
                        logger.info(f"Trying search selector: {selector}")
                        search_success = await self.behavior.human_type(page, selector, query)
                        if search_success:
                            logger.info(f"Successfully found search box with: {selector}")
                            break
                    except Exception as e:
                        logger.warning(f"Search selector {selector} failed: {e}")
                        continue
                if not search_success:
                    logger.error("Failed to find or use search box")
                    return []
                
                # Submit search with multiple methods
                try:
                    logger.info("Submitting search...")
                    await page.keyboard.press("Enter")
                    await page.wait_for_timeout(random.uniform(3000, 6000))
                except Exception as e:
                    logger.warning(f"Enter key failed, trying click: {e}")
                    try:
                        search_button = await page.query_selector("input[type='submit'], button[type='submit'], [aria-label*='Search']")
                        if search_button:
                            await search_button.click()
                            await page.wait_for_timeout(random.uniform(3000, 6000))
                    except Exception as e2:
                        logger.error(f"Both search methods failed: {e2}")
                        return []
                
                # Check for CAPTCHA with retry logic
                if not await self.handle_captcha(page, max_retries=3):
                    logger.error("CAPTCHA detected and not resolved after multiple attempts")
                    return []
                
                page_num = 0
                consecutive_failures = 0
                max_consecutive_failures = 5  # Increased tolerance for exhaustive search
                no_results_count = 0
                max_no_results = 3  # Allow more empty pages before stopping
                
                logger.info("🔄 Starting EXHAUSTIVE pagination - will continue until no more results available")
                
                while consecutive_failures < max_consecutive_failures and no_results_count < max_no_results:
                    current_page = await self.get_current_page_number(page)
                    logger.info(f"Scraping page {page_num + 1} (Google page {current_page})")
                    
                    # Apply rate limiting before scraping
                    await self.rate_limiter.wait_if_needed(f"Scraping page {page_num + 1}")
                    
                    try:
                        # Extract results from current page with retry logic
                        page_results = await self.extract_search_results_with_retry(page, max_retries=3)
                        
                        if page_results:
                            # Store page data as a group for efficient API processing
                            page_data = {
                                "page_number": page_num + 1,
                                "google_page": current_page,
                                "results": page_results,
                                "page_content": await self.get_page_text_content(page),  # Get full page text
                                "timestamp": datetime.now().isoformat()
                            }
                            all_pages_data.append(page_data)
                            
                            # Report success to rate limiter
                            self.rate_limiter.report_success()
                            
                            consecutive_failures = 0  # Reset failure counter on success
                            no_results_count = 0  # Reset no results counter
                            
                            total_results = sum(len(p["results"]) for p in all_pages_data)
                            logger.info(f"✅ Extracted {len(page_results)} results from page {page_num + 1} | Total results: {total_results}")
                        else:
                            # Report error to rate limiter for backoff
                            self.rate_limiter.report_error("No results found on page")
                            
                            consecutive_failures += 1
                            no_results_count += 1
                            logger.warning(f"⚠️ No results found on page {page_num + 1} (failure {consecutive_failures}/{max_consecutive_failures}, no results {no_results_count}/{max_no_results})")
                        
                        # Check if there are more pages available before trying to navigate
                        if not await self.has_more_results(page):
                            logger.info("🏁 EXHAUSTIVE SEARCH COMPLETE: No more pages available from Google")
                            break
                        
                        next_success = await self.navigate_to_next_page_with_retry(page, max_retries=2)
                        if not next_success:
                            logger.info("❌ Failed to navigate to next page after retries")
                            # Try alternative next page methods ONLY ONCE
                            if not await self.try_alternative_next_page_methods(page):
                                logger.info("🏁 EXHAUSTIVE SEARCH COMPLETE: All navigation methods failed - reached end of results")
                                break
                        
                        page_num += 1
                        
                        # Progress logging every 5 pages
                        if page_num % 5 == 0:
                            total_results = sum(len(p["results"]) for p in all_pages_data)
                            logger.info(f"📊 PROGRESS UPDATE: Completed {page_num} pages, collected {total_results} total results")
                        
                        # Adaptive delays based on success rate
                        if consecutive_failures > 0:
                            delay = random.uniform(15000, 30000)  # Longer delay if having issues
                            logger.info(f"😴 Taking adaptive break due to issues: {delay/1000:.1f}s")
                        elif page_num % 10 == 0:
                            delay = random.uniform(30000, 45000)  # Longer break every 10 pages
                            logger.info(f"😴 Taking extended break (every 10 pages): {delay/1000:.1f}s")
                        else:
                            delay = random.uniform(5000, 10000)  # Normal delay
                        
                        await page.wait_for_timeout(delay)
                        
                    except Exception as e:
                        consecutive_failures += 1
                        logger.error(f"❌ Error on page {page_num + 1}: {e}")
                        
                        if consecutive_failures >= max_consecutive_failures:
                            logger.error(f"💥 Too many consecutive failures ({consecutive_failures}), stopping exhaustive search")
                            break
                        
                        # Wait longer before retry
                        retry_delay = 30000 + random.uniform(0, 15000)  # 30-45 seconds
                        logger.info(f"⏳ Waiting {retry_delay/1000:.1f}s before retry due to error...")
                        await page.wait_for_timeout(retry_delay)
                
            except Exception as e:
                logger.error(f"Error during scraping: {e}")
            finally:
                try:
                    await context.close()
                    logger.info("Browser context closed successfully")
                except Exception as e:
                    logger.warning(f"Error closing browser context: {e}")
        
        total_results = sum(len(p["results"]) for p in all_pages_data)
        logger.info(f"Total pages scraped: {len(all_pages_data)}")
        logger.info(f"Total results scraped: {total_results}")
        
        # Save results to cache if enabled
        if self.cache_enabled and self.cache and all_pages_data:
            logger.info(f"💾 Saving {len(all_pages_data)} pages to cache...")
            self._save_pages_to_cache(query, all_pages_data)
            logger.info(f"✅ Results cached successfully (will expire in {self.cache.default_ttl_hours}h)")
        
        return all_pages_data  # Return page-grouped data instead of flat list
    
    def _get_cached_pages(self, query: str, max_pages: int) -> List[Dict]:
        """Retrieve all cached pages for a query
        
        Args:
            query: Search query
            max_pages: Maximum number of pages to retrieve
        
        Returns:
            List of cached page data dictionaries
        """
        cached_pages = []
        
        for page_num in range(1, max_pages + 1):
            cached_page = self.cache.get_cached_scrape(query, page_num)
            
            if cached_page:
                # Extract the actual data from cache metadata
                page_data = cached_page.get('data', cached_page)
                cached_pages.append(page_data)
            else:
                # If any page is missing, we need to re-scrape all
                # This ensures consistency
                if page_num == 1:
                    # First page not cached means nothing is cached
                    return []
                else:
                    # Partial cache - return what we have but log it
                    logger.info(f"⚠️ Partial cache found ({len(cached_pages)} pages), using cached data")
                    return cached_pages
        
        return cached_pages
    
    def _save_pages_to_cache(self, query: str, pages_data: List[Dict]):
        """Save scraped pages to cache
        
        Args:
            query: Search query
            pages_data: List of page data dictionaries
        """
        saved_count = 0
        
        for page_data in pages_data:
            page_num = page_data.get('page_number', 0)
            
            if self.cache.save_scrape_cache(query, page_num, page_data):
                saved_count += 1
        
        logger.info(f"💾 Saved {saved_count}/{len(pages_data)} pages to cache")


# Usage example
async def main():
    scraper = GoogleScraper()
    query = '"online coach" AND ("Canada" OR "Toronto") AND ("@gmail.com" OR "@yahoo.com" OR "@outlook.com")'
    results = await scraper.scrape_google_search(query, max_pages=5)
    
    for i, result in enumerate(results[:3]):  # Show first 3 results
        print(f"\nResult {i+1}:")
        print(f"Title: {result['title']}")
        print(f"URL: {result['url']}")
        print(f"Text: {result['text'][:200]}...")


if __name__ == "__main__":
    asyncio.run(main())
