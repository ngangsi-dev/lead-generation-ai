import asyncio
import random
from typing import List, Dict, Optional
from datetime import datetime
import os
from loguru import logger

class AdvancedSearchStrategy:
    """Advanced strategies for handling high-volume search results"""
    
    def __init__(self, scraper, ai_processor):
        self.scraper = scraper
        self.ai_processor = ai_processor
        # Remove limits - we want ALL results
        self.exhaustive_mode = True
        logger.info("🎯 AdvancedSearchStrategy initialized in EXHAUSTIVE MODE - will collect ALL available results")
        
    def generate_location_variants(self, base_query: str) -> List[str]:
        """Split broad searches into location-specific queries"""
        locations = [
            "Toronto", "Vancouver", "Montreal", "Calgary", "Ottawa", 
            "Edmonton", "Winnipeg", "Quebec City", "Hamilton", "London Ontario",
            "Victoria", "Halifax", "Saskatoon", "Regina", "Kitchener"
        ]
        
        queries = []
        for location in locations:
            # Replace generic location terms with specific cities
            location_query = base_query.replace(
                '("Canada" OR "Toronto" OR "Vancouver")', 
                f'"{location}"'
            )
            queries.append(location_query)
        
        return queries
    
    def generate_service_variants(self, base_query: str) -> List[str]:
        """Split broad searches into service-specific queries"""
        service_variants = [
            "life coach", "business coach", "career coach", "executive coach",
            "wellness coach", "fitness coach", "nutrition coach", "mindset coach",
            "relationship coach", "confidence coach", "productivity coach"
        ]
        
        queries = []
        for service in service_variants:
            service_query = base_query.replace('"life coach"', f'"{service}"')
            queries.append(service_query)
        
        return queries
    
    def generate_platform_variants(self, base_query: str) -> List[str]:
        """Search across different platforms"""
        platforms = [
            'site:instagram.com',
            'site:linkedin.com', 
            'site:facebook.com',
            'site:twitter.com',
            'site:youtube.com'
        ]
        
        queries = []
        for platform in platforms:
            platform_query = f'{platform} AND {base_query.replace("site:instagram.com", "").strip()}'
            queries.append(platform_query)
        
        return queries
    
    async def multi_query_search(self, base_query: str, strategy: str = "location") -> List[Dict]:
        """Execute multiple targeted queries instead of one broad query - EXHAUSTIVE MODE"""
        logger.info(f"🎯 Starting EXHAUSTIVE multi-query search with {strategy} strategy")
        
        if strategy == "location":
            queries = self.generate_location_variants(base_query)
        elif strategy == "service":
            queries = self.generate_service_variants(base_query)
        elif strategy == "platform":
            queries = self.generate_platform_variants(base_query)
        else:
            queries = [base_query]
        
        all_results = []
        
        logger.info(f"Generated {len(queries)} targeted queries - EXHAUSTIVE search on each")
        
        for i, query in enumerate(queries):
            logger.info(f"🔍 EXHAUSTIVE Query {i+1}/{len(queries)}: {query}")
            
            try:
                # EXHAUSTIVE search - no page limit, scrape until no more results
                results = await self.scraper.scrape_google_search(query, max_pages=999999)  # Effectively unlimited
                if results:
                    all_results.extend(results)
                    logger.info(f"✅ EXHAUSTIVE search found {len(results)} results for query {i+1} | Total collected: {len(all_results)}")
                else:
                    logger.warning(f"⚠️ No results for query {i+1}")
                
                # Delay between queries to avoid rate limiting
                if i < len(queries) - 1:
                    delay = random.uniform(15, 30)
                    logger.info(f"😴 Waiting {delay:.1f}s between EXHAUSTIVE queries...")
                    await asyncio.sleep(delay)
                    
            except Exception as e:
                logger.error(f"❌ Error with EXHAUSTIVE query {i+1}: {e}")
                continue
        
        # Remove duplicates
        unique_results = self._deduplicate_results(all_results)
        logger.info(f"🎯 EXHAUSTIVE multi-query search completed: {len(unique_results)} unique results from {len(all_results)} total")
        
        return unique_results
    
    def _deduplicate_results(self, results: List[Dict]) -> List[Dict]:
        """Remove duplicate results based on URL and content similarity"""
        seen_urls = set()
        seen_titles = set()
        unique_results = []
        
        for result in results:
            url = result.get("url", "").strip()
            title = result.get("title", "").strip().lower()
            
            # Skip if we've seen this URL
            if url and url in seen_urls:
                continue
                
            # Skip if we've seen very similar title
            title_words = set(title.split())
            is_duplicate = False
            for seen_title in seen_titles:
                seen_words = set(seen_title.split())
                if len(title_words.intersection(seen_words)) / max(len(title_words), len(seen_words)) > 0.8:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                if url:
                    seen_urls.add(url)
                if title:
                    seen_titles.add(title)
                unique_results.append(result)
        
        return unique_results
    
    async def adaptive_search(self, base_query: str, exhaustive: bool = True) -> List[Dict]:
        """EXHAUSTIVE adaptive search that collects ALL available results using multiple strategies"""
        logger.info(f"🎯 Starting EXHAUSTIVE ADAPTIVE SEARCH - will collect ALL available results")
        
        all_results = []
        strategies = ["location", "service", "platform"]
        
        for strategy in strategies:
            logger.info(f"🔄 EXHAUSTIVE {strategy} strategy...")
            strategy_results = await self.multi_query_search(base_query, strategy)
            
            # Merge and deduplicate
            combined = all_results + strategy_results
            all_results = self._deduplicate_results(combined)
            
            logger.info(f"📊 After {strategy} strategy: {len(all_results)} unique results total")
            
            # Break between strategies
            if strategy != strategies[-1]:
                delay = random.uniform(60, 120)  # Longer breaks for exhaustive search
                logger.info(f"😴 Strategy break: {delay:.1f}s...")
                await asyncio.sleep(delay)
        
        logger.info(f"🎉 EXHAUSTIVE ADAPTIVE SEARCH completed: {len(all_results)} TOTAL results collected")
        return all_results
    
    async def time_based_search(self, base_query: str, time_ranges: Optional[List[str]] = None) -> List[Dict]:
        """Search with time-based filtering for fresh results"""
        if not time_ranges:
            time_ranges = ["past month", "past 3 months", "past year"]
        
        logger.info(f"📅 Starting time-based search with {len(time_ranges)} time ranges")
        
        all_results = []
        
        for time_range in time_ranges:
            # Add time-based operators to query
            time_query = f"{base_query} after:{self._get_date_for_range(time_range)}"
            logger.info(f"🕒 Searching: {time_range}")
            
            try:
                results = await self.scraper.scrape_google_search(time_query, 10)
                if results:
                    # Tag results with time range
                    for result in results:
                        result['time_range'] = time_range
                    all_results.extend(results)
                    logger.info(f"✅ Found {len(results)} results for {time_range}")
                
                # Delay between time ranges
                await asyncio.sleep(random.uniform(15, 30))
                
            except Exception as e:
                logger.error(f"❌ Error with {time_range}: {e}")
                continue
        
        unique_results = self._deduplicate_results(all_results)
        logger.info(f"📅 Time-based search completed: {len(unique_results)} unique results")
        
        return unique_results
    
    def _get_date_for_range(self, time_range: str) -> str:
        """Convert time range to date format for Google search"""
        from datetime import datetime, timedelta
        
        now = datetime.now()
        if "month" in time_range:
            if "3" in time_range:
                date = now - timedelta(days=90)
            else:
                date = now - timedelta(days=30)
        elif "year" in time_range:
            date = now - timedelta(days=365)
        else:
            date = now - timedelta(days=7)  # Default to week
        
        return date.strftime("%Y-%m-%d")


# Example usage function
async def demo_advanced_strategies():
    """Demonstrate advanced search strategies"""
    from google_scraper import GoogleScraper
    from ai_processor import AIDataProcessor
    
    scraper = GoogleScraper()
    ai_processor = AIDataProcessor()
    strategy = AdvancedSearchStrategy(scraper, ai_processor)
    
    base_query = '"life coach" AND ("Canada") AND ("@gmail.com" OR "@yahoo.com")'
    
    print("🎯 Testing Advanced Search Strategies")
    print("="*50)
    
    # Strategy 1: Multi-query by location
    print("\n1. Testing Location-based Multi-query...")
    location_results = await strategy.multi_query_search(base_query, "location")
    print(f"Location strategy: {len(location_results)} results")
    
    # Strategy 2: Adaptive search
    print("\n2. Testing Adaptive Search...")
    adaptive_results = await strategy.adaptive_search(base_query)
    print(f"Adaptive strategy: {len(adaptive_results)} results")
    
    # Strategy 3: Time-based search
    print("\n3. Testing Time-based Search...")
    time_results = await strategy.time_based_search(base_query)
    print(f"Time-based strategy: {len(time_results)} results")

if __name__ == "__main__":
    asyncio.run(demo_advanced_strategies())
