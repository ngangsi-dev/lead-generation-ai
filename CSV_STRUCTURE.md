# Expected CSV Column Structure After Deduplication

After the Global Deduplication system is integrated, your `leads_contact_1.csv` will have these columns:

## Complete Column List (24 columns)

### Core Lead Information (10 columns)
1. `name` - Lead's full name
2. `email` - Email address (primary key for deduplication)
3. `company` - Company/business name
4. `location` - Geographic location
5. `social_media` - Social media profile URL
6. `whatsapp` - WhatsApp number (if available)
7. `source_url` - Original URL where lead was found
8. `source_title` - Title/description from source
9. `niche` - Current niche for this lead
10. `extraction_timestamp` - When lead was extracted

### Lead Enrichment Fields (10 columns) - *Optional, when LEAD_ENRICHMENT_ENABLED=true*
11. `business_size` - solo, small_team, agency, enterprise
12. `decision_maker_title` - owner, ceo, manager, etc.
13. `business_description` - One sentence description
14. `services_offered` - Comma-separated service list
15. `estimated_followers` - Approximate follower count
16. `engagement_level` - high, medium, low
17. `pricing_visible` - yes/no
18. `pricing_amount` - Price if visible
19. `competitors_mentioned` - List of competitors
20. `enrichment_status` - success/failed

### Deduplication Fields (4 columns) - *Always Added*
21. `is_duplicate` - Boolean (True/False)
22. `duplicate_in_niches` - Comma-separated list of other niches
23. `first_seen_date` - Timestamp when first discovered
24. `total_niche_appearances` - Integer count of niche appearances

## Example Rows

### Example 1: New Lead (First Discovery)
```csv
name,email,niche,is_duplicate,duplicate_in_niches,first_seen_date,total_niche_appearances
John Smith,john@example.com,business coaching,False,,2024-02-04T10:30:00,1
```

### Example 2: Duplicate Lead (Found in Another Niche)
```csv
name,email,niche,is_duplicate,duplicate_in_niches,first_seen_date,total_niche_appearances
John Smith,john@example.com,life coaching,True,"business coaching",2024-02-04T10:30:00,2
```

### Example 3: Multi-Niche Lead (Found in 3+ Niches)
```csv
name,email,niche,is_duplicate,duplicate_in_niches,first_seen_date,total_niche_appearances
John Smith,john@example.com,marketing consultant,True,"business coaching, life coaching",2024-02-04T10:30:00,3
```

## How to Use These Columns

### Filter New Leads Only
```python
import pandas as pd

df = pd.read_csv('leads_contact_1.csv')
new_leads = df[df['is_duplicate'] == False]
```

### Find Cross-Niche Leads
```python
cross_niche = df[df['total_niche_appearances'] > 1]
```

### Analyze Niche Overlap
```python
# Which niches do your leads span?
df['duplicate_in_niches'].value_counts()
```

## Notes

- **Backward Compatibility**: Existing CSV files without these columns will continue to work
- **New Columns Added Automatically**: When you run the pipeline after this update, new columns will appear
- **Enrichment Fields Optional**: Only populated when LEAD_ENRICHMENT_ENABLED=true
- **Deduplication Fields Always Present**: Even if empty for new leads

## Testing the New Structure

Run a small test campaign to see the new columns:

```bash
# Run a test query
python lead_generation_pipeline.py

# Check the CSV
python -c "import pandas as pd; df = pd.read_csv('./leads_output/leads_contact_1.csv'); print(df.columns.tolist())"
```

You should see all 24 columns (or 14 if enrichment is disabled).
