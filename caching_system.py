import hashlib
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Optional, Any
from loguru import logger


class CachingSystem:
    """Smart caching system to avoid redundant scraping and API calls"""
    
    def __init__(self, cache_dir: str = "./cache", default_ttl_hours: int = 24):
        """Initialize caching system
        
        Args:
            cache_dir: Directory to store cache files
            default_ttl_hours: Default time-to-live for cache entries in hours
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.default_ttl_hours = default_ttl_hours
        
        # Create subdirectories for different cache types
        self.scrape_cache_dir = self.cache_dir / "scrape_results"
        self.ai_cache_dir = self.cache_dir / "ai_results"
        self.scrape_cache_dir.mkdir(exist_ok=True)
        self.ai_cache_dir.mkdir(exist_ok=True)
        
        logger.info(f"🗂️  Caching system initialized: {self.cache_dir}")
        logger.info(f"⏰ Default cache TTL: {default_ttl_hours} hours")
    
    def get_cache_key(self, query: str, page_num: int = None, cache_type: str = "scrape") -> str:
        """Generate unique cache key from query and page number
        
        Args:
            query: Search query string
            page_num: Page number (optional)
            cache_type: Type of cache (scrape/ai)
        
        Returns:
            MD5 hash of the cache key
        """
        if page_num is not None:
            key_string = f"{cache_type}_{query}_{page_num}"
        else:
            key_string = f"{cache_type}_{query}"
        
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def is_cache_valid(self, cache_file: Path, max_age_hours: int = None) -> bool:
        """Check if cache file exists and is still valid
        
        Args:
            cache_file: Path to cache file
            max_age_hours: Maximum age in hours (uses default if None)
        
        Returns:
            True if cache is valid, False otherwise
        """
        if not cache_file.exists():
            return False
        
        max_age = max_age_hours if max_age_hours is not None else self.default_ttl_hours
        
        try:
            file_modified_time = datetime.fromtimestamp(cache_file.stat().st_mtime)
            age = datetime.now() - file_modified_time
            is_valid = age < timedelta(hours=max_age)
            
            if is_valid:
                hours_old = age.total_seconds() / 3600
                logger.debug(f"✅ Cache hit: {cache_file.name} ({hours_old:.1f}h old)")
            else:
                logger.debug(f"❌ Cache expired: {cache_file.name}")
            
            return is_valid
            
        except Exception as e:
            logger.warning(f"⚠️  Error checking cache validity: {e}")
            return False
    
    def get_cached_scrape(self, query: str, page_num: int, max_age_hours: int = None) -> Optional[Dict]:
        """Retrieve cached scraping results
        
        Args:
            query: Search query
            page_num: Page number
            max_age_hours: Maximum cache age (uses default if None)
        
        Returns:
            Cached data if valid, None otherwise
        """
        cache_key = self.get_cache_key(query, page_num, "scrape")
        cache_file = self.scrape_cache_dir / f"{cache_key}.json"
        
        if self.is_cache_valid(cache_file, max_age_hours):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    logger.info(f"💾 Using cached scrape results for page {page_num}")
                    return data
            except Exception as e:
                logger.warning(f"⚠️  Error reading cache file: {e}")
                return None
        
        return None
    
    def save_scrape_cache(self, query: str, page_num: int, data: Dict) -> bool:
        """Save scraping results to cache
        
        Args:
            query: Search query
            page_num: Page number
            data: Data to cache
        
        Returns:
            True if successful, False otherwise
        """
        cache_key = self.get_cache_key(query, page_num, "scrape")
        cache_file = self.scrape_cache_dir / f"{cache_key}.json"
        
        try:
            # Add metadata
            cache_data = {
                'cached_at': datetime.now().isoformat(),
                'query': query,
                'page_num': page_num,
                'data': data
            }
            
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2)
            
            logger.debug(f"💾 Saved scrape results to cache: page {page_num}")
            return True
            
        except Exception as e:
            logger.warning(f"⚠️  Error saving to cache: {e}")
            return False
    
    def get_cached_ai_result(self, query: str, max_age_hours: int = None) -> Optional[Any]:
        """Retrieve cached AI processing results
        
        Args:
            query: AI query/prompt
            max_age_hours: Maximum cache age
        
        Returns:
            Cached result if valid, None otherwise
        """
        cache_key = self.get_cache_key(query, cache_type="ai")
        cache_file = self.ai_cache_dir / f"{cache_key}.json"
        
        if self.is_cache_valid(cache_file, max_age_hours):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    logger.info(f"💾 Using cached AI result")
                    return data.get('result')
            except Exception as e:
                logger.warning(f"⚠️  Error reading AI cache: {e}")
                return None
        
        return None
    
    def save_ai_cache(self, query: str, result: Any) -> bool:
        """Save AI processing results to cache
        
        Args:
            query: AI query/prompt
            result: AI result to cache
        
        Returns:
            True if successful, False otherwise
        """
        cache_key = self.get_cache_key(query, cache_type="ai")
        cache_file = self.ai_cache_dir / f"{cache_key}.json"
        
        try:
            cache_data = {
                'cached_at': datetime.now().isoformat(),
                'query_hash': cache_key,
                'result': result
            }
            
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2)
            
            logger.debug(f"💾 Saved AI result to cache")
            return True
            
        except Exception as e:
            logger.warning(f"⚠️  Error saving AI cache: {e}")
            return False
    
    def clear_cache(self, cache_type: str = "all") -> int:
        """Clear cache files
        
        Args:
            cache_type: Type to clear ('scrape', 'ai', or 'all')
        
        Returns:
            Number of files deleted
        """
        deleted_count = 0
        
        if cache_type in ["scrape", "all"]:
            for cache_file in self.scrape_cache_dir.glob("*.json"):
                try:
                    cache_file.unlink()
                    deleted_count += 1
                except Exception as e:
                    logger.warning(f"⚠️  Error deleting {cache_file}: {e}")
        
        if cache_type in ["ai", "all"]:
            for cache_file in self.ai_cache_dir.glob("*.json"):
                try:
                    cache_file.unlink()
                    deleted_count += 1
                except Exception as e:
                    logger.warning(f"⚠️  Error deleting {cache_file}: {e}")
        
        logger.info(f"🗑️  Cleared {deleted_count} cache files")
        return deleted_count
    
    def clear_expired_cache(self, max_age_hours: int = None) -> int:
        """Remove only expired cache files
        
        Args:
            max_age_hours: Age threshold in hours
        
        Returns:
            Number of files deleted
        """
        max_age = max_age_hours if max_age_hours is not None else self.default_ttl_hours
        deleted_count = 0
        
        for cache_dir in [self.scrape_cache_dir, self.ai_cache_dir]:
            for cache_file in cache_dir.glob("*.json"):
                if not self.is_cache_valid(cache_file, max_age):
                    try:
                        cache_file.unlink()
                        deleted_count += 1
                    except Exception as e:
                        logger.warning(f"⚠️  Error deleting expired cache: {e}")
        
        logger.info(f"🗑️  Cleared {deleted_count} expired cache files")
        return deleted_count
    
    def get_cache_stats(self) -> Dict:
        """Get cache statistics
        
        Returns:
            Dictionary with cache statistics
        """
        scrape_files = list(self.scrape_cache_dir.glob("*.json"))
        ai_files = list(self.ai_cache_dir.glob("*.json"))
        
        total_size = sum(f.stat().st_size for f in scrape_files + ai_files)
        
        return {
            'scrape_cache_count': len(scrape_files),
            'ai_cache_count': len(ai_files),
            'total_files': len(scrape_files) + len(ai_files),
            'total_size_mb': total_size / (1024 * 1024),
            'cache_dir': str(self.cache_dir)
        }
    
    def print_cache_stats(self):
        """Print cache statistics"""
        stats = self.get_cache_stats()
        
        print("\n" + "="*50)
        print("📊 CACHE STATISTICS")
        print("="*50)
        print(f"Scrape Cache Files: {stats['scrape_cache_count']}")
        print(f"AI Cache Files: {stats['ai_cache_count']}")
        print(f"Total Files: {stats['total_files']}")
        print(f"Total Size: {stats['total_size_mb']:.2f} MB")
        print(f"Cache Directory: {stats['cache_dir']}")
        print("="*50 + "\n")


if __name__ == "__main__":
    # Test the caching system
    cache = CachingSystem(cache_dir="./cache_test", default_ttl_hours=24)
    
    # Test scrape caching
    test_query = "AI Louisiana instagram.com"
    test_data = {
        'page_number': 1,
        'results': [
            {'title': 'Test AI Company', 'url': 'https://example.com'},
            {'title': 'Another AI Business', 'url': 'https://example2.com'}
        ]
    }
    
    print("Testing scrape cache...")
    cache.save_scrape_cache(test_query, 1, test_data)
    cached = cache.get_cached_scrape(test_query, 1)
    
    if cached:
        print("✅ Cache retrieval successful!")
        print(f"Cached data: {cached['data']}")
    else:
        print("❌ Cache retrieval failed")
    
    # Test AI caching
    print("\nTesting AI cache...")
    ai_query = "Extract contact info from: John Doe, john@example.com"
    ai_result = {'name': 'John Doe', 'email': 'john@example.com'}
    
    cache.save_ai_cache(ai_query, ai_result)
    cached_ai = cache.get_cached_ai_result(ai_query)
    
    if cached_ai:
        print("✅ AI cache retrieval successful!")
        print(f"Cached AI result: {cached_ai}")
    else:
        print("❌ AI cache retrieval failed")
    
    # Print stats
    cache.print_cache_stats()
