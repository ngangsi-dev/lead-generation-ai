import time
import random
import asyncio
from collections import deque
from typing import Optional
from loguru import logger


class SmartRateLimiter:
    """Intelligent rate limiter with adaptive delays and exponential backoff"""
    
    def __init__(self, requests_per_minute: int = 30, burst_size: int = 5):
        """Initialize rate limiter
        
        Args:
            requests_per_minute: Maximum requests allowed per minute
            burst_size: Number of requests allowed in quick succession
        """
        self.requests_per_minute = requests_per_minute
        self.burst_size = burst_size
        self.request_times = deque(maxlen=requests_per_minute)
        self.consecutive_errors = 0
        self.total_requests = 0
        self.total_errors = 0
        self.start_time = time.time()
        
        logger.info(f"⏱️  Rate limiter initialized: {requests_per_minute} requests/min, burst size: {burst_size}")
    
    async def wait_if_needed(self, operation_type: str = "request"):
        """Adaptive delay based on recent activity and error history
        
        Args:
            operation_type: Description of operation for logging
        """
        now = time.time()
        
        # Remove requests older than 1 minute
        while self.request_times and now - self.request_times[0] > 60:
            self.request_times.popleft()
        
        # Check if at rate limit
        current_rate = len(self.request_times)
        
        if current_rate >= self.requests_per_minute:
            # At rate limit - wait until oldest request expires
            sleep_time = 60 - (now - self.request_times[0]) + random.uniform(1, 3)
            logger.warning(f"⏸️  Rate limit reached ({current_rate}/{self.requests_per_minute}), waiting {sleep_time:.1f}s")
            await asyncio.sleep(sleep_time)
        
        # Add exponential backoff for consecutive errors
        if self.consecutive_errors > 0:
            backoff = min(300, (2 ** self.consecutive_errors) + random.uniform(0, 5))
            logger.warning(f"⏸️  Error backoff: {self.consecutive_errors} consecutive errors, waiting {backoff:.1f}s")
            await asyncio.sleep(backoff)
        
        # Standard random delay between requests (human-like behavior)
        base_delay = random.uniform(2, 5)
        
        # Increase delay if request rate is high
        if current_rate > self.requests_per_minute * 0.8:
            base_delay *= 1.5  # 50% slower when near limit
            logger.debug(f"⏱️  Near rate limit ({current_rate}/{self.requests_per_minute}), increased delay to {base_delay:.1f}s")
        
        await asyncio.sleep(base_delay)
        
        # Record this request
        self.request_times.append(time.time())
        self.total_requests += 1
        
        logger.debug(f"✓ {operation_type} allowed ({current_rate + 1}/{self.requests_per_minute} in last minute)")
    
    def report_success(self):
        """Reset error counter on successful operation"""
        if self.consecutive_errors > 0:
            logger.info(f"✅ Success after {self.consecutive_errors} errors - resetting backoff")
        self.consecutive_errors = 0
    
    def report_error(self, error_message: Optional[str] = None):
        """Increment error counter and log for adaptive backoff
        
        Args:
            error_message: Optional error description for logging
        """
        self.consecutive_errors += 1
        self.total_errors += 1
        
        next_backoff = min(300, (2 ** self.consecutive_errors))
        
        if error_message:
            logger.error(f"❌ Error reported: {error_message}")
        
        logger.warning(f"⚠️  Consecutive errors: {self.consecutive_errors}, next backoff: {next_backoff:.0f}s")
    
    def get_current_rate(self) -> int:
        """Get current requests in the last minute
        
        Returns:
            Number of requests in last 60 seconds
        """
        now = time.time()
        # Clean old requests
        while self.request_times and now - self.request_times[0] > 60:
            self.request_times.popleft()
        
        return len(self.request_times)
    
    def can_make_request(self) -> bool:
        """Check if a request can be made without waiting
        
        Returns:
            True if under rate limit, False otherwise
        """
        current_rate = self.get_current_rate()
        return current_rate < self.requests_per_minute
    
    def get_wait_time(self) -> float:
        """Calculate how long to wait before next request
        
        Returns:
            Seconds to wait (0 if can proceed immediately)
        """
        if self.can_make_request():
            return 0.0
        
        now = time.time()
        if self.request_times:
            oldest_request = self.request_times[0]
            return max(0, 60 - (now - oldest_request))
        
        return 0.0
    
    def get_statistics(self) -> dict:
        """Get rate limiter statistics
        
        Returns:
            Dictionary with statistics
        """
        uptime = time.time() - self.start_time
        current_rate = self.get_current_rate()
        
        return {
            'total_requests': self.total_requests,
            'total_errors': self.total_errors,
            'consecutive_errors': self.consecutive_errors,
            'current_rate_per_minute': current_rate,
            'max_rate_per_minute': self.requests_per_minute,
            'uptime_seconds': uptime,
            'average_rate_per_minute': (self.total_requests / uptime * 60) if uptime > 0 else 0,
            'error_rate': (self.total_errors / self.total_requests * 100) if self.total_requests > 0 else 0
        }
    
    def print_statistics(self):
        """Print formatted statistics"""
        stats = self.get_statistics()
        
        print("\n" + "="*50)
        print("⏱️  RATE LIMITER STATISTICS")
        print("="*50)
        print(f"Total Requests: {stats['total_requests']}")
        print(f"Total Errors: {stats['total_errors']}")
        print(f"Error Rate: {stats['error_rate']:.2f}%")
        print(f"Consecutive Errors: {stats['consecutive_errors']}")
        print(f"Current Rate: {stats['current_rate_per_minute']}/{stats['max_rate_per_minute']} per minute")
        print(f"Average Rate: {stats['average_rate_per_minute']:.1f} per minute")
        print(f"Uptime: {stats['uptime_seconds']:.1f} seconds")
        print("="*50 + "\n")
    
    def reset(self):
        """Reset the rate limiter state"""
        self.request_times.clear()
        self.consecutive_errors = 0
        self.total_requests = 0
        self.total_errors = 0
        self.start_time = time.time()
        logger.info("🔄 Rate limiter reset")


class GlobalRateLimiter:
    """Global rate limiter for managing multiple limiters"""
    
    _instances = {}
    
    @classmethod
    def get_limiter(cls, name: str, requests_per_minute: int = 30, burst_size: int = 5) -> SmartRateLimiter:
        """Get or create a named rate limiter
        
        Args:
            name: Limiter identifier (e.g., 'scraper', 'api', 'ai')
            requests_per_minute: Maximum requests per minute
            burst_size: Burst size
        
        Returns:
            SmartRateLimiter instance
        """
        if name not in cls._instances:
            logger.info(f"Creating new rate limiter: {name}")
            cls._instances[name] = SmartRateLimiter(requests_per_minute, burst_size)
        
        return cls._instances[name]
    
    @classmethod
    def get_all_statistics(cls) -> dict:
        """Get statistics for all limiters
        
        Returns:
            Dictionary mapping limiter names to their statistics
        """
        return {name: limiter.get_statistics() for name, limiter in cls._instances.items()}
    
    @classmethod
    def print_all_statistics(cls):
        """Print statistics for all rate limiters"""
        if not cls._instances:
            print("No rate limiters active")
            return
        
        print("\n" + "="*60)
        print("📊 GLOBAL RATE LIMITER STATISTICS")
        print("="*60)
        
        for name, limiter in cls._instances.items():
            stats = limiter.get_statistics()
            print(f"\n{name.upper()}:")
            print(f"  Requests: {stats['total_requests']} | Errors: {stats['total_errors']} ({stats['error_rate']:.1f}%)")
            print(f"  Current Rate: {stats['current_rate_per_minute']}/{stats['max_rate_per_minute']}/min")
            print(f"  Average Rate: {stats['average_rate_per_minute']:.1f}/min")
        
        print("="*60 + "\n")


if __name__ == "__main__":
    # Test the rate limiter
    async def test_rate_limiter():
        limiter = SmartRateLimiter(requests_per_minute=10, burst_size=3)
        
        print("Testing rate limiter with 15 requests...")
        
        for i in range(15):
            await limiter.wait_if_needed(f"Request {i+1}")
            
            # Simulate some errors
            if i == 5 or i == 6:
                limiter.report_error(f"Simulated error {i+1}")
            else:
                limiter.report_success()
            
            print(f"✓ Request {i+1} completed")
        
        limiter.print_statistics()
    
    # Run test
    asyncio.run(test_rate_limiter())
