# Automated Lead Generation System

A comprehensive system that automatically scrapes Google search results for leads, processes them with AI (DeepSeek), and exports structured data to CSV format.

## 🚀 Features

- **Automated Google Scraping**: Human-like browsing behavior to avoid detection
- **AI-Powered Data Extraction**: Uses DeepSeek AI to structure raw search data
- **Smart Lead Processing**: Extracts names, emails, social media, phone numbers, companies, and locations
- **CSV Export**: Multiple export formats with deduplication and validation
- **Scheduled Execution**: Runs automatically at specified times
- **Anti-Detection**: Proxy support, CAPTCHA handling, and human behavior simulation
- **Comprehensive Logging**: Detailed logs and execution reports

## 📋 Requirements

- Python 3.8+
- DeepSeek API key (for AI processing)
- Optional: Proxy service (BrightData recommended)
- Optional: CAPTCHA solving service (Capsolver)

## 🛠️ Installation

1. **Clone or download the system files**

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

3. **Install scheduler dependencies (optional):**
   ```bash
   pip install -r requirements_scheduler.txt
   ```

4. **Configure environment variables:**
   - Copy `.env.example` to `.env`
   - Add your API keys and configuration:
   ```
   DEEPSEEK_API_KEY=your_deepseek_api_key_here
   BRIGHTDATA_USER=your_proxy_username (optional)
   BRIGHTDATA_PASS=your_proxy_password (optional)
   ```

## 🏃‍♂️ Quick Start

### 1. Test the System
```bash
python lead_generation_pipeline.py --test
```

### 2. Run Manual Execution
```bash
python lead_generation_pipeline.py
```

### 3. Start Automated Scheduler
```bash
python scheduler.py
```

### 4. Scheduler Commands
```bash
python scheduler.py --test      # Test execution
python scheduler.py --manual    # Manual execution
python scheduler.py --status    # Show status
python scheduler.py --help      # Show help
```

## 📁 File Structure

```
W/
├── google_scraper.py           # Google search scraping with anti-detection
├── ai_processor.py             # AI data processing with DeepSeek
├── csv_exporter.py             # CSV export and data validation
├── lead_generation_pipeline.py # Main pipeline coordinator
├── scheduler.py                # Automated scheduling system
├── requirements.txt            # Core dependencies
├── requirements_scheduler.txt  # Scheduler dependencies
├── .env.example               # Environment configuration template
├── README.md                  # This file
└── leads_output/              # Output directory (created automatically)
    ├── leads_YYYYMMDD_HHMMSS.csv
    ├── master_leads.csv
    ├── lead_report_YYYYMMDD_HHMMSS.txt
    └── pipeline_results_YYYYMMDD_HHMMSS.json
```

## 🔧 Configuration

### Environment Variables (.env)

```bash
# Required - DeepSeek AI API
DEEPSEEK_API_KEY=your_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com

# Optional - Proxy Configuration
BRIGHTDATA_USER=your_proxy_username
BRIGHTDATA_PASS=your_proxy_password
PROXY_SERVER=brd.superproxy.io:22225

# Optional - CAPTCHA Solving
CAPSOLVER_API_KEY=your_capsolver_api_key

# Search Configuration
DEFAULT_QUERY="online coach" AND ("Canada" OR "Toronto") AND ("@gmail.com" OR "@yahoo.com" OR "@outlook.com")
MAX_PAGES=10
OUTPUT_DIR=./leads_output

# Scheduler Configuration
SCHEDULE_HOUR=2
SCHEDULE_MINUTE=0
TIMEZONE=America/Toronto
```

### Search Query Examples

```bash
# Online coaches in Canada
"online coach" AND ("Canada" OR "Toronto") AND ("@gmail.com" OR "@yahoo.com" OR "@outlook.com")

# Fitness trainers in specific cities
"personal trainer" AND ("Vancouver" OR "Calgary") AND "@gmail.com"

# Business coaches with phone numbers
"business coach" AND "Canada" AND ("phone" OR "contact")

# Wellness coaches with social media
"wellness coach" AND ("Instagram" OR "Facebook") AND "@yahoo.com"
```

## 🎯 Output Files

### 1. Main Lead CSV (`leads_YYYYMMDD_HHMMSS.csv`)
Contains all extracted leads with columns:
- `name`: Person's full name
- `email`: Email address (gmail/yahoo/outlook only)
- `company`: Business/company name
- `location`: Canadian city/province
- `social_media`: Social media handles/URLs
- `whatsapp`: Phone/WhatsApp numbers
- `source_url`: Original search result URL
- `source_title`: Original search result title
- `extraction_timestamp`: When the data was extracted

### 2. Filtered Exports
- `leads_with_phone_YYYYMMDD_HHMMSS.csv`: Leads with phone numbers
- `leads_with_social_YYYYMMDD_HHMMSS.csv`: Leads with social media
- `leads_Toronto_YYYYMMDD_HHMMSS.csv`: Location-specific leads

### 3. Master Database (`master_leads.csv`)
Cumulative database of all extracted leads with automatic deduplication

### 4. Reports and Logs
- `lead_report_YYYYMMDD_HHMMSS.txt`: Detailed analysis report
- `pipeline_results_YYYYMMDD_HHMMSS.json`: Execution metadata
- `scheduler.log`: Scheduler execution logs

## 🤖 AI Processing

The system uses DeepSeek AI to extract structured information from raw search results:

1. **Smart Extraction**: Identifies names, emails, companies from unstructured text
2. **Validation**: Ensures email formats match target providers
3. **Location Recognition**: Detects Canadian cities and provinces
4. **Contact Discovery**: Finds phone numbers and social media handles
5. **Fallback Processing**: Uses regex patterns if AI processing fails

## 🛡️ Anti-Detection Features

### Browser Stealth
- Removes automation indicators
- Mimics real browser fingerprints
- Random user agents and viewport sizes
- Human-like mouse movements and typing

### Behavioral Simulation
- Variable delays between actions
- Random scrolling patterns
- Occasional "typos" while typing
- Realistic page interaction

### Network Protection
- Proxy rotation support
- Request rate limiting
- Session management
- CAPTCHA detection and handling

## 📊 Monitoring and Maintenance

### Execution Tracking
- Success/failure rates
- Performance metrics
- Error logging
- Automated notifications (customizable)

### Data Quality
- Email validation
- Duplicate detection
- Data completeness scoring
- Export statistics

### System Health
- Memory usage monitoring
- Network connectivity checks
- API rate limit management
- Automatic error recovery

## 🚨 Important Considerations

### Legal Compliance
- Review Google's Terms of Service
- Ensure compliance with GDPR/CCPA
- Implement data retention policies
- Obtain necessary permissions for data collection

### Performance Optimization
- Use residential proxies for better success rates
- Monitor API usage costs (DeepSeek)
- Implement request throttling
- Regular system maintenance

### Security
- Secure API key storage
- Regular dependency updates
- Access logging
- Data encryption (if required)

## 🔍 Troubleshooting

### Common Issues

1. **No results scraped**
   - Check internet connection
   - Verify proxy configuration
   - Try different search queries
   - Check for CAPTCHA blocking

2. **AI processing fails**
   - Verify DeepSeek API key
   - Check API rate limits
   - Review API endpoint URL
   - Test with smaller batches

3. **Scheduler not running**
   - Check system permissions
   - Verify timezone settings
   - Review log files
   - Test manual execution first

### Debug Mode
Run with debug logging:
```bash
export PYTHONPATH=$PYTHONPATH:.
python -c "import logging; logging.basicConfig(level=logging.DEBUG); import asyncio; from lead_generation_pipeline import LeadGenerationPipeline; asyncio.run(LeadGenerationPipeline().test_pipeline())"
```

## 🆘 Support

### Log Analysis
Check these files for troubleshooting:
- `scheduler.log`: Scheduler execution logs
- `leads_output/pipeline_results_*.json`: Detailed execution results

### Performance Tuning
Adjust these parameters based on your needs:
- `MAX_PAGES`: Number of search result pages
- `DELAY_BETWEEN_REQUESTS`: Speed vs. detection risk
- Batch size in AI processing

### Getting Help
1. Check the logs for specific error messages
2. Verify all API keys are correctly configured
3. Test individual components separately
4. Review the environment configuration

---

**Note**: This system is designed for legitimate lead generation purposes. Ensure compliance with all applicable laws and terms of service when using automated data collection tools.
