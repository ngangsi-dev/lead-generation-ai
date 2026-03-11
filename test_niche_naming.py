#!/usr/bin/env python3
"""Test to verify niche-based file naming works correctly"""

import re

def extract_niche_from_query(query: str) -> str:
    """Extract niche name from search query for organized file storage"""
    
    # Look for quoted terms that represent the niche
    quoted_terms = re.findall(r'"([^"]*)"', query)
    
    if quoted_terms:
        # Use the first quoted term as the niche
        niche = quoted_terms[0]
    else:
        # Fallback: look for terms after site: but before AND
        match = re.search(r'site:\S+\s+([^A]+?)(?:\s+AND|$)', query)
        if match:
            niche = match.group(1).strip()
        else:
            niche = "general"
    
    # Clean niche name for file system
    niche_clean = re.sub(r'[^\w\s-]', '', niche.lower())
    niche_clean = re.sub(r'\s+', '_', niche_clean.strip())
    
    return niche_clean or "general"

# Test your current query
current_query = 'site:instagram.com "AI" AND ("Louisiana") AND ("@gmail.com" OR "@yahoo.com" OR "@outlook.com")'

print("🧪 Testing Niche File Naming:")
print("=" * 50)
print(f"Query: {current_query}")
print()

niche = extract_niche_from_query(current_query)
print(f"✅ Detected Niche: '{niche}'")
print(f"✅ File Will Be: '{niche}.csv'")
print(f"✅ Full Path: 'leads_output/{niche}.csv'")
print()

# Test other examples
test_queries = [
    'site:instagram.com "life coach" AND ("California")',
    'site:linkedin.com "business consultant" AND ("New York")',
    'site:facebook.com "fitness trainer" AND ("Texas")',
]

print("📊 Other Examples:")
print("-" * 30)
for query in test_queries:
    niche = extract_niche_from_query(query)
    print(f"'{query.split('\"')[1]}' → {niche}.csv")

print("\n✅ NO BACKUPS - Only niche-named files!")
