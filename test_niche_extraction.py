#!/usr/bin/env python3
"""Test niche extraction from queries"""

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

# Test queries
test_queries = [
    'site:instagram.com "Automation Tools" AND ("Wyoming") AND ("@gmail.com" OR "@yahoo.com" OR "@outlook.com")',
    'site:instagram.com "life coach" AND ("California") AND "@gmail.com"',
    'site:linkedin.com "business consultant" AND ("New York") AND ("@yahoo.com")',
    'site:facebook.com "fitness trainer" AND ("Texas") AND "@outlook.com"'
]

print("🧪 Testing Niche Extraction:")
print("=" * 50)

for query in test_queries:
    niche = extract_niche_from_query(query)
    print(f"Query: {query[:60]}...")
    print(f"Niche: {niche}")
    print(f"File: master_leads_{niche}.csv")
    print("-" * 30)
