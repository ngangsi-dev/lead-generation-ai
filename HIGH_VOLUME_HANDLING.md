# Handling High-Volume Search Results (>20 Pages)

## The Problem
When search results exceed 20 pages, Google's pagination becomes unreliable and the script could encounter infinite loops or miss valuable data.

## Current Solutions Implemented

### 1. ✅ **Smart Strategy Detection**
The system automatically detects if a query is likely to return high-volume results:

```python
def _query_likely_high_volume(self, query: str) -> bool:
    """Detect broad queries that typically return >20 pages"""
    broad_terms = ["coach", "consultant", "trainer", "therapist"]
    broad_locations = ["Canada", "United States", "America"]
    
    # Returns True if query has broad terms + broad locations
    # and lacks specific qualifiers
```

### 2. ✅ **Adaptive Multi-Query Strategy**
When high-volume is detected, the system switches to advanced strategies:

#### **Location-Based Splitting**
Instead of: `"life coach" AND "Canada"`
The system creates:
- `"life coach" AND "Toronto"`
- `"life coach" AND "Vancouver"`  
- `"life coach" AND "Montreal"`
- `"life coach" AND "Calgary"`
- ...15 specific cities

#### **Service-Based Splitting**
Instead of: `"coach" AND "Canada"`
The system creates:
- `"life coach" AND "Canada"`
- `"business coach" AND "Canada"`
- `"career coach" AND "Canada"`
- `"wellness coach" AND "Canada"`
- ...10+ specific coaching types

#### **Platform-Based Splitting**
Instead of: General search across all sites
The system creates:
- `site:instagram.com "life coach" Canada`
- `site:linkedin.com "life coach" Canada`
- `site:facebook.com "life coach" Canada`
- `site:twitter.com "life coach" Canada`

### 3. ✅ **Intelligent Result Distribution**
- **Page Budget**: If 5 strategies × 4 pages each = 20 total pages
- **Automatic Deduplication**: Removes duplicate URLs and similar titles
- **Target-Based**: Stops when reaching target (e.g., 200 results)

## Configuration Options

### Environment Variables (.env)
```properties
# Enable/disable advanced strategies
USE_ADVANCED_STRATEGIES=true

# Target number of results to collect
TARGET_RESULTS=200

# Max pages per individual query (when using strategies)
MAX_PAGES=15
```

## How It Works in Practice

### Example: High-Volume Query
**Original Query**: `"coach" AND "Canada" AND "@gmail.com"`

**System Detection**: ✅ High-volume detected (broad terms + broad location)

**Strategy Execution**:
1. **Location Strategy** (5 queries × 3 pages = 15 pages total)
   - Toronto: 45 results
   - Vancouver: 38 results  
   - Montreal: 42 results
   - Calgary: 35 results
   - Ottawa: 28 results

2. **Service Strategy** (if more results needed)
   - Life coach: 52 results
   - Business coach: 48 results
   - Career coach: 31 results

3. **Result Processing**:
   - Total collected: 319 results
   - After deduplication: 287 unique results
   - Target reached: ✅ (>200)

## Benefits of This Approach

### ✅ **No Infinite Loops**
- Each individual query is limited to 3-4 pages
- System never attempts >20 pages on any single query

### ✅ **Better Coverage**
- Multiple targeted queries often find different results
- Location-specific searches find local coaches
- Service-specific searches find niche specialists

### ✅ **Higher Quality Results**
- More specific queries = more relevant results
- Less generic content, more targeted leads

### ✅ **Reliable Performance**
- Predictable page limits per query
- Graceful handling of failed individual queries
- Automatic retry and fallback strategies

## Manual Override Options

### Force Standard Strategy
```bash
# Disable advanced strategies for specific run
USE_ADVANCED_STRATEGIES=false python lead_generation_pipeline.py
```

### Adjust Target Results
```bash
# Get more results
TARGET_RESULTS=500 python lead_generation_pipeline.py

# Get fewer results faster  
TARGET_RESULTS=100 python lead_generation_pipeline.py
```

### Custom Query Strategy
```python
# In the script, you can manually force a strategy:
pipeline = LeadGenerationPipeline()
results = await pipeline.advanced_strategy.multi_query_search(
    base_query="your query", 
    strategy="location"  # or "service" or "platform"
)
```

## Performance Comparison

### Standard Approach (20 pages limit)
- ❌ Hits Google's pagination limit
- ❌ May miss results due to broad search
- ❌ Risk of infinite loops
- ⚠️ ~200 results maximum

### Advanced Multi-Query Approach  
- ✅ No pagination limit issues
- ✅ Better geographic/niche coverage
- ✅ Reliable stopping conditions
- ✅ 200-500+ results possible

## Monitoring and Logs

The system provides detailed logging:
```
📊 High-volume query detected, using advanced strategies...
🎯 Starting adaptive search targeting 200 results
🔄 Trying location strategy...
Generated 15 targeted queries, 3 pages each
🔍 Query 1/15: "life coach" AND "Toronto"
✅ Found 45 results for query 1
😴 Waiting 15.3s between queries...
📊 Total unique results so far: 287
🎉 Adaptive search completed: 287 total results
```

This approach ensures you get comprehensive results without hitting Google's limitations or creating infinite loops.
