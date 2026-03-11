# Search Terms CSV Guide

## Overview
The lead generation pipeline now supports reading search parameters from a CSV file called **`search term.csv`** for streamlined campaign management.

## CSV File Format

### Required File Name
- **`search term.csv`** (must be in the same directory as the script)

### Column Headers (Exact Match Required)
```csv
site,Niche Name,city
```

### Example Content
```csv
site,Niche Name,city
instagram.com,AI,Edmonton
instagram.com,life coach,Los Angeles
linkedin.com,business consultant,New York
instagram.com,fitness trainer,Houston
facebook.com,wellness coach,Miami
```

## Search Query Construction

For each row in the CSV, the script constructs a Google search query using this template:

```
site:[site] "[Niche Name]" AND ("[city]") AND ("@gmail.com" OR "@yahoo.com" OR "@outlook.com")
```

### Example Transformation
**CSV Row:**
```
instagram.com,AI,Edmonton
```

**Generated Query:**
```
site:instagram.com "AI" AND ("Edmonton") AND ("@gmail.com" OR "@yahoo.com" OR "@outlook.com")
```

## How to Run

### Method 1: Default (No Command)
Simply run the script without any arguments:
```bash
python lead_generation_pipeline.py
```
This will automatically read from `search term.csv` and process all rows sequentially.

### Method 2: Explicit Command
Use the `--search-terms` command:
```bash
python lead_generation_pipeline.py --search-terms
```

## Execution Flow

1. **Read CSV**: Loads all rows from `search term.csv`
2. **Sequential Processing**: Processes one row at a time
3. **Query Construction**: Builds search query for current row
4. **Scraping**: Runs browser automation and scrapes data
5. **Wait for Completion**: Waits for scraping to finish completely
6. **Next Row**: Moves to next row and repeats until all rows are processed
7. **Summary**: Displays campaign statistics

## Features

### Sequential Processing
- Processes one search term at a time
- Waits for each search to complete before starting the next
- Prevents overwhelming the system or triggering rate limits
- 2-second pause between searches

### Automatic Niche Detection
- Automatically extracts niche name from query
- Creates separate CSV files for each niche
- Example: `AI.csv`, `life_coach.csv`, etc.

### Comprehensive Logging
- Shows progress for each search term
- Displays: site, niche, city, and generated query
- Reports success/failure status
- Provides detailed statistics

## Sample Output

```
🚀 Starting Campaign from 'search term.csv'
📝 SEQUENTIAL MODE: Processing one search term at a time
============================================================
🎯 Found 10 search terms to process
============================================================

============================================================
📊 Processing Search Term 1/10
============================================================
🌐 Site: instagram.com
🎯 Niche: AI
📍 City: Edmonton
🔍 Query: site:instagram.com "AI" AND ("Edmonton") AND ("@gmail.com" OR "@yahoo.com" OR "@outlook.com")
============================================================

✅ Search Term 1 COMPLETED
📧 Found 45 valid leads
⏱️  Duration: 12.3 minutes
💾 Saved to: AI.csv

⏳ Pausing 2 seconds before next search term...
```

## Campaign Summary

At the end of the campaign, you'll see:

```
============================================================
🎉 SEARCH TERMS CAMPAIGN COMPLETED!
============================================================
⏱️  Total Duration: 98.5 minutes
📊 Search Terms Processed: 10
✅ Successful: 9
❌ Failed: 1
💰 Total Leads Found: 342
📊 Average: 38.0 leads per search term
⚡ Speed: 0.09 searches/minute
============================================================
```

## Notes

### Important Rules
1. **Column Names**: Must be exactly `site`, `Niche Name`, `city` (case-sensitive)
2. **Email Section**: The email domains are hardcoded and constant
3. **No Brackets**: Square brackets in the template are for reference only - they don't appear in the actual query
4. **One at a Time**: All searches run sequentially, not in parallel

### Tips
- Start with a small CSV file to test (2-3 rows)
- Verify your CSV formatting before running
- Monitor the first few searches to ensure they're working correctly
- Check the `leads_output/` folder for generated CSV files

### Troubleshooting
- If the file is not found, the script will create a sample `search term.csv`
- Missing columns will cause rows to be skipped with a warning
- Empty values will be included as empty strings in the query
- Check logs for detailed error messages

## Legacy Support

The script still supports the old `queries.csv` format. Use:
```bash
python lead_generation_pipeline.py --campaign
```

This maintains backward compatibility with existing workflows.
