import asyncio
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import json
import traceback
import pandas as pd
import csv

# Add current directory to path for imports
sys.path.append(str(Path(__file__).parent))

from google_scraper import GoogleScraper
from alternative_scraper import AlternativeScraper
from ai_processor import AIDataProcessor
from csv_exporter import CSVExporter
from advanced_search_strategies import AdvancedSearchStrategy
from query_manager import QueryManager
from lead_enricher import LeadEnricher
from global_deduplicator import GlobalDeduplicator
from dotenv import load_dotenv
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()


class LeadGenerationPipeline:
    """Main pipeline that coordinates scraping, AI processing, and CSV export"""
    
    def __init__(self):
        # Check if caching should be enabled (default: True)
        cache_enabled = os.getenv('CACHE_ENABLED', 'true').lower() == 'true'
        cache_ttl_hours = int(os.getenv('CACHE_TTL_HOURS', '24'))
        
        self.scraper = GoogleScraper(
            use_proxy=bool(os.getenv('BRIGHTDATA_USER')),
            proxy_config=self._get_proxy_config() if os.getenv('BRIGHTDATA_USER') else {},
            cache_enabled=cache_enabled,
            cache_ttl_hours=cache_ttl_hours
        )
        self.alternative_scraper = AlternativeScraper()
        self.ai_processor = AIDataProcessor()
        self.csv_exporter = CSVExporter(
            output_dir=os.getenv('OUTPUT_DIR', './leads_output')
        )
        self.advanced_strategy = AdvancedSearchStrategy(self.scraper, self.ai_processor)
        self.query_manager = QueryManager("queries.csv")
        
        # Initialize lead enricher (optional, controlled by env variable)
        enrichment_enabled = os.getenv('LEAD_ENRICHMENT_ENABLED', 'false').lower() == 'true'
        self.lead_enricher = LeadEnricher(self.ai_processor, enabled=enrichment_enabled)
        
        # Initialize global deduplicator
        output_dir = os.getenv('OUTPUT_DIR', './leads_output')
        self.deduplicator = GlobalDeduplicator(leads_output_dir=output_dir)
        logger.info("🔍 Global deduplication enabled - tracking cross-niche leads")
        
        # Configuration for EXHAUSTIVE search
        self.default_query = os.getenv('DEFAULT_QUERY', 
            'site:instagram.com "AI" AND ("Edmonton") AND ("@gmail.com" OR "@yahoo.com" OR "@outlook.com")')
        self.max_pages = int(os.getenv('MAX_PAGES', 999999))  # Effectively unlimited for exhaustive search
        self.use_advanced_strategies = os.getenv('USE_ADVANCED_STRATEGIES', 'true').lower() == 'true'
        # Remove target_results limit - we want ALL results
        self.exhaustive_mode = True
        
        # CSV file for search terms
        self.search_terms_csv = "search term.csv"
        
        logger.info("🎯 Lead Generation Pipeline initialized in EXHAUSTIVE MODE")
        logger.info("📊 Will collect ALL available results until search is completely exhausted")
    
    def read_search_terms(self) -> List[Dict]:
        """Read search terms from 'search term.csv' file"""
        search_terms = []
        csv_path = Path(self.search_terms_csv)
        
        if not csv_path.exists():
            logger.error(f"❌ Search terms file '{self.search_terms_csv}' not found!")
            logger.info("💡 Creating template file 'search term.csv'...")
            self._create_template_csv()
            logger.info("📝 Please fill in your search terms and run the script again.")
            logger.info("   Required columns: site, Niche Name, city")
            logger.info("   Example: instagram.com, AI, Edmonton")
            return search_terms
        
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Validate required columns
                    if 'site' in row and 'Niche Name' in row and 'city' in row:
                        # Skip empty rows
                        if row['site'].strip() and row['Niche Name'].strip() and row['city'].strip():
                            search_terms.append({
                                'site': row['site'].strip(),
                                'niche': row['Niche Name'].strip(),
                                'city': row['city'].strip()
                            })
                    else:
                        logger.warning(f"⚠️  Skipping row with missing columns: {row}")
            
            if len(search_terms) == 0:
                logger.error("❌ No valid search terms found in the file!")
                logger.info("📝 Please add your search terms to 'search term.csv' and try again.")
                return search_terms
            
            logger.info(f"✅ Loaded {len(search_terms)} search terms from '{self.search_terms_csv}'")
            return search_terms
            
        except Exception as e:
            logger.error(f"❌ Error reading search terms file: {e}")
            return []
    
    def _create_template_csv(self):
        """Create an empty template search term.csv file with headers only"""
        template_data = [
            ['site', 'Niche Name', 'city']
        ]
        
        try:
            with open(self.search_terms_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerows(template_data)
            logger.info(f"✅ Created template file: {self.search_terms_csv}")
        except Exception as e:
            logger.error(f"❌ Error creating template file: {e}")
    
    def build_search_query(self, site: str, niche: str, city: str) -> str:
        """Build search query from CSV parameters"""
        # Format: site:[site] "[Niche Name]" AND ("[city]") AND ("@gmail.com" OR "@yahoo.com" OR "@outlook.com")
        query = f'site:{site} "{niche}" AND ("{city}") AND ("@gmail.com" OR "@yahoo.com" OR "@outlook.com")'
        return query
    
    def _extract_niche_from_query(self, query: str) -> str:
        """Extract niche name from search query for organized file storage"""
        import re
        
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
    
    def _get_proxy_config(self) -> Dict:
        """Returns proxy configuration if available"""
        return {
            "server": os.getenv('PROXY_SERVER', 'brd.superproxy.io:22225'),
            "username": os.getenv('BRIGHTDATA_USER'),
            "password": os.getenv('BRIGHTDATA_PASS')
        }
    
    def _deduplicate_results(self, results: List[Dict]) -> List[Dict]:
        """Remove duplicate results based on URL"""
        seen_urls = set()
        unique_results = []
        
        for result in results:
            url = result.get("url", "").strip()
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(result)
            elif not url:
                # Keep results without URLs (might still be valuable)
                unique_results.append(result)
        
        return unique_results
    
    def _query_likely_high_volume(self, query: str) -> bool:
        """Determine if a query is likely to return many results (>20 pages)"""
        # Broad terms that typically return many results
        broad_terms = [
            "coach", "consultant", "trainer", "therapist", "advisor", 
            "instructor", "teacher", "mentor", "specialist", "expert"
        ]
        
        # Location indicators that suggest broad search
        broad_locations = [
            "Canada", "United States", "America", "UK", "Australia"
        ]
        
        query_lower = query.lower()
        
        # Check for broad terms without specific qualifiers
        has_broad_term = any(term in query_lower for term in broad_terms)
        has_broad_location = any(loc in query_lower for loc in broad_locations)
        
        # If query has broad terms and locations, likely high volume
        if has_broad_term and has_broad_location:
            return True
        
        # Check for absence of specific qualifiers
        specific_qualifiers = [
            "site:", "filetype:", "intitle:", "inurl:", 
            "certification", "certified", "licensed"
        ]
        
        has_specific = any(qual in query_lower for qual in specific_qualifiers)
        
        # Broad term without specific qualifiers = high volume
        return has_broad_term and not has_specific
    
    async def run_full_pipeline(self, query: Optional[str] = None, max_pages: Optional[int] = None) -> Dict:
        """Runs the complete lead generation pipeline in EXHAUSTIVE MODE - collects ALL results"""
        start_time = datetime.now()
        
        # Use defaults if not provided
        query = query or self.default_query
        max_pages = max_pages or self.max_pages
        
        logger.info(f"🚀 Starting EXHAUSTIVE lead generation pipeline")
        logger.info(f"📝 Query: {query}")
        logger.info(f"🎯 EXHAUSTIVE MODE: Will scrape ALL available results until completely exhausted")
        
        results = {
            "success": False,
            "start_time": start_time.isoformat(),
            "query": query,
            "niche": "",
            "max_pages": "UNLIMITED (Exhaustive)",
            "scraped_pages": 0,
            "scraped_results": 0,
            "processed_results": 0,
            "valid_leads": 0,
            "csv_file": "",
            "error": None,
            "api_calls_saved": 0
        }
        
        try:
            # Step 1: Google search with PAGE-BASED collection
            logger.info("🔍 Step 1: Starting EXHAUSTIVE search with PAGE-BASED processing...")
            
            pages_data = await self.scraper.scrape_google_search(query, max_pages)
            
            # Calculate total results from all pages
            total_results = sum(len(page.get('results', [])) for page in pages_data)
            results["scraped_pages"] = len(pages_data)
            results["scraped_results"] = total_results
            results["scraper_used"] = ["google_page_based"]
            
            if not pages_data:
                logger.warning("No pages scraped from Google search")
                results["error"] = "No pages scraped from Google search"
                return results
            
            logger.info(f"✅ Scraped {len(pages_data)} pages containing {total_results} total results")
            
            # Step 2: Process with AI using YOUR EFFICIENT PAGE-BASED METHOD
            logger.info("🤖 Step 2: Processing pages with AI using EFFICIENT PAGE-BASED approach...")
            logger.info(f"🎯 YOUR METHOD: {len(pages_data)} API calls instead of {total_results} calls!")
            
            processed_data = await self.ai_processor.process_pages_batch(pages_data)
            results["processed_results"] = len(processed_data)
            
            # Filter for valid leads (those with email addresses) - already done in page processing
            valid_leads = processed_data  # process_pages_batch already filters for emails
            results["valid_leads"] = len(valid_leads)
            
            # Calculate API savings from page-based approach
            results["api_calls_saved"] = total_results - len(pages_data)
            savings_percent = ((total_results - len(pages_data)) / total_results * 100) if total_results > 0 else 0
            
            logger.info(f"💰 COST SAVINGS: {results['api_calls_saved']} API calls saved ({savings_percent:.1f}% reduction)")
            logger.info(f"🎯 Used {len(pages_data)} calls instead of {total_results} calls!")
            
            if not valid_leads:
                logger.warning("No valid leads found (no email addresses extracted)")
                results["error"] = "No valid leads found"
                return results
            
            logger.info(f"✅ Found {len(valid_leads)} valid leads with email addresses")
            
            # Step 2.5: Enrich leads with business intelligence (if enabled)
            if self.lead_enricher.enabled:
                logger.info(f"🔍 Step 2.5: Enriching {len(valid_leads)} leads with business intelligence...")
                valid_leads = await self.lead_enricher.enrich_leads(valid_leads, batch_size=3)
                results["enrichment_stats"] = self.lead_enricher.get_statistics()
                logger.info(f"✅ Enrichment complete: {self.lead_enricher.total_enriched} enriched, {self.lead_enricher.total_errors} failed")
            
            # Step 2.6: Check for duplicates across niches
            niche = self._extract_niche_from_query(query)
            logger.info(f"🔍 Step 2.6: Checking for duplicates across all niches...")
            valid_leads = self.deduplicator.check_duplicates(valid_leads, current_niche=niche)
            
            # Count duplicate statistics
            duplicate_count = sum(1 for lead in valid_leads if lead.get('is_duplicate', False))
            cross_niche_count = sum(1 for lead in valid_leads if lead.get('is_duplicate', False) and lead.get('duplicate_in_niches', ''))
            new_count = len(valid_leads) - duplicate_count
            
            results["duplicate_stats"] = {
                "new_leads": new_count,
                "duplicates": duplicate_count,
                "cross_niche_duplicates": cross_niche_count
            }
            
            logger.info(f"📊 Duplicate analysis: {new_count} new, {duplicate_count} duplicates ({cross_niche_count} cross-niche)")
            
            # Invalidate cache after processing to reload updated data next time
            self.deduplicator.invalidate_cache()
            
            # Step 3: Save to NICHE-SPECIFIC master CSV
            niche = self._extract_niche_from_query(query)
            logger.info(f"📁 Detected niche: '{niche}'")
            logger.info(f"📊 Step 3: Saving leads to niche-specific master CSV...")
            
            # Save to niche-specific master file
            niche_master_file = self.csv_exporter.save_to_niche_master(valid_leads, niche)
            results["csv_file"] = f"{niche}.csv"
            results["niche"] = niche
            
            # Simple session summary log
            logger.info(f"📊 Query processed: {query}")
            logger.info(f"📈 This session: {len(valid_leads)} leads")
            logger.info(f"📁 Saved to: {results['csv_file']}")
            
            results["success"] = True
            end_time = datetime.now()
            results["end_time"] = end_time.isoformat()
            results["duration_minutes"] = (end_time - start_time).total_seconds() / 60
            
            logger.info(f"🎉 Pipeline completed successfully!")
            logger.info(f"⏱️  Duration: {results['duration_minutes']:.1f} minutes")
            logger.info(f"📧 Valid leads: {len(valid_leads)}")
            logger.info(f"� Niche: {results.get('niche', 'unknown')}")
            logger.info(f"�💾 All leads saved to: {results['csv_file']}")
            
        except Exception as e:
            logger.error(f"❌ Pipeline failed with error: {e}")
            logger.error(traceback.format_exc())
            results["error"] = str(e)
            results["end_time"] = datetime.now().isoformat()
        
        # Save pipeline results
        self._save_pipeline_results(results)
        
        return results
    
    def _save_pipeline_results(self, results: Dict):
        """Saves pipeline execution results to JSON file"""
        output_dir = Path(os.getenv('OUTPUT_DIR', './leads_output'))
        output_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = output_dir / f"pipeline_results_{timestamp}.json"
        
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        logger.info(f"📋 Pipeline results saved to {results_file}")
    
    async def test_pipeline(self):
        """Runs a test with limited scope and safe parameters"""
        logger.info("🧪 Running test pipeline...")
        test_query = '"life coach" AND "Toronto" AND "@gmail.com"'
        results = await self.run_full_pipeline(test_query, max_pages=3)  # Limited to 3 pages for testing
        
        print("\n" + "="*50)
        print("TEST PIPELINE RESULTS")
        print("="*50)
        print(f"Success: {results['success']}")
        print(f"Scraped results: {results['scraped_results']}")
        print(f"Valid leads: {results['valid_leads']}")
        if results['csv_file']:
            print(f"CSV file: {results['csv_file']}")
        if results['error']:
            print(f"Error: {results['error']}")
        print("="*50)
        
        return results
    
    async def run_automated_campaign(self, priority: Optional[str] = None, parallel: bool = False, max_concurrent: int = 3):
        """Run through all pending queries from CSV automatically
        
        Args:
            priority: Filter by priority (high/medium/low)
            parallel: Enable parallel processing (default: False for sequential)
            max_concurrent: Max concurrent queries when parallel=True (default: 3)
        """
        logger.info("🚀 Starting AUTOMATED CAMPAIGN MODE")
        if parallel:
            logger.info(f"⚡ PARALLEL MODE: Processing {max_concurrent} queries simultaneously")
        else:
            logger.info("📝 SEQUENTIAL MODE: Processing one query at a time")
        logger.info("="*60)
        
        # Get pending queries
        if priority:
            pending_queries = self.query_manager.get_query_by_priority(priority)
            logger.info(f"📋 Running {priority} priority queries only")
        else:
            pending_queries = self.query_manager.get_pending_queries()
            logger.info("📋 Running all pending queries")
        
        if not pending_queries:
            logger.info("📭 No pending queries found in queries.csv")
            logger.info("💡 Add queries to queries.csv and try again")
            return
        
        # Show initial status
        self.query_manager.print_status_summary()
        
        logger.info(f"🎯 Found {len(pending_queries)} pending queries to process")
        logger.info("="*60)
        
        campaign_start = datetime.now()
        
        if parallel:
            # Process queries in parallel
            results_summary = await self._run_parallel_campaign(pending_queries, max_concurrent)
        else:
            # Process queries sequentially (original behavior)
            results_summary = await self._run_sequential_campaign(pending_queries)
        
        # Campaign summary
        campaign_end = datetime.now()
        campaign_duration = (campaign_end - campaign_start).total_seconds() / 60
        
        print("\n" + "="*60)
        print("🎉 AUTOMATED CAMPAIGN COMPLETED!")
        print("="*60)
        print(f"⏱️  Total Duration: {campaign_duration:.1f} minutes")
        print(f"📊 Queries Processed: {len(pending_queries)}")
        print(f"✅ Successful: {results_summary['successful']}")
        print(f"❌ Failed: {results_summary['failed']}")
        print(f"💰 Total Leads Found: {results_summary['total_leads']}")
        if results_summary['successful'] > 0:
            print(f"📊 Average: {results_summary['total_leads']/results_summary['successful']:.1f} leads per query")
            print(f"⚡ Speed: {results_summary['successful']/campaign_duration:.2f} queries/minute")
        print("="*60)
        
        # Show final status
        self.query_manager.print_status_summary()
        
        logger.info("🏁 Campaign execution complete!")
    
    async def _run_sequential_campaign(self, pending_queries: List):
        """Process queries one at a time (original behavior)"""
        successful_queries = 0
        failed_queries = 0
        total_leads = 0
        
        for i, query_config in enumerate(pending_queries, 1):
            logger.info(f"\n{'='*60}")
            logger.info(f"📊 Processing Query {i}/{len(pending_queries)}")
            logger.info(f"{'='*60}")
            logger.info(f"🎯 Niche: {query_config['niche']}")
            logger.info(f"📍 Location: {query_config['location']}")
            logger.info(f"🌐 Platform: {query_config['platform']}")
            logger.info(f"⭐ Priority: {query_config['priority']}")
            logger.info(f"📝 Query: {query_config['query_string']}")
            logger.info(f"{'='*60}\n")
            
            try:
                # Mark as running
                self.query_manager.mark_query_running(query_config['id'])
                
                # Run the pipeline for this specific query
                results = await self.run_full_pipeline(
                    query_config['query_string'],
                    query_config['max_pages']
                )
                
                if results['success']:
                    # Mark as completed
                    self.query_manager.mark_query_completed(
                        query_config['id'], 
                        results['valid_leads'],
                        results.get('duration_minutes', 0)
                    )
                    
                    successful_queries += 1
                    total_leads += results['valid_leads']
                    
                    logger.info(f"\n✅ Query {i} COMPLETED")
                    logger.info(f"📧 Found {results['valid_leads']} valid leads")
                    logger.info(f"⏱️  Duration: {results.get('duration_minutes', 0):.1f} minutes")
                    logger.info(f"💾 Saved to: {results.get('csv_file', 'N/A')}")
                else:
                    # Mark as failed
                    error_msg = results.get('error', 'Unknown error')
                    self.query_manager.mark_query_failed(query_config['id'], error_msg)
                    failed_queries += 1
                    
                    logger.error(f"\n❌ Query {i} FAILED")
                    logger.error(f"Error: {error_msg}")
                
            except Exception as e:
                logger.error(f"\n❌ Query {i} EXCEPTION: {e}")
                logger.error(traceback.format_exc())
                self.query_manager.mark_query_failed(query_config['id'], str(e))
                failed_queries += 1
        
        return {
            'successful': successful_queries,
            'failed': failed_queries,
            'total_leads': total_leads
        }
    
    async def run_from_search_terms_csv(self):
        """Run campaign from 'search term.csv' - processes each row sequentially"""
        logger.info("🚀 Starting Campaign from 'search term.csv'")
        logger.info("📝 SEQUENTIAL MODE: Processing one search term at a time")
        logger.info("="*60)
        
        # Read search terms from CSV
        search_terms = self.read_search_terms()
        
        if not search_terms:
            logger.error("❌ No search terms loaded. Cannot proceed.")
            logger.error("📝 Please add your search terms to 'search term.csv' and run again.")
            print("\n" + "="*60)
            print("⚠️  SETUP REQUIRED")
            print("="*60)
            print("Please edit 'search term.csv' and add your search terms.")
            print("\nFormat:")
            print("  site,Niche Name,city")
            print("  instagram.com,AI,Edmonton")
            print("  linkedin.com,business consultant,New York")
            print("\nThen run the script again to start processing.")
            print("="*60 + "\n")
            return
        
        logger.info(f"🎯 Found {len(search_terms)} search terms to process")
        logger.info("="*60)
        
        campaign_start = datetime.now()
        successful_queries = 0
        failed_queries = 0
        total_leads = 0
        
        # Process each search term sequentially
        for i, term in enumerate(search_terms, 1):
            logger.info(f"\n{'='*60}")
            logger.info(f"📊 Processing Search Term {i}/{len(search_terms)}")
            logger.info(f"{'='*60}")
            logger.info(f"🌐 Site: {term['site']}")
            logger.info(f"🎯 Niche: {term['niche']}")
            logger.info(f"📍 City: {term['city']}")
            
            # Build search query
            query = self.build_search_query(term['site'], term['niche'], term['city'])
            logger.info(f"🔍 Query: {query}")
            logger.info(f"{'='*60}\n")
            
            try:
                # Run the pipeline for this specific query
                results = await self.run_full_pipeline(query, self.max_pages)
                
                if results['success']:
                    successful_queries += 1
                    total_leads += results['valid_leads']
                    
                    logger.info(f"\n✅ Search Term {i} COMPLETED")
                    logger.info(f"📧 Found {results['valid_leads']} valid leads")
                    logger.info(f"⏱️  Duration: {results.get('duration_minutes', 0):.1f} minutes")
                    logger.info(f"💾 Saved to: {results.get('csv_file', 'N/A')}")
                else:
                    failed_queries += 1
                    error_msg = results.get('error', 'Unknown error')
                    
                    logger.error(f"\n❌ Search Term {i} FAILED")
                    logger.error(f"Error: {error_msg}")
                
            except Exception as e:
                logger.error(f"\n❌ Search Term {i} EXCEPTION: {e}")
                logger.error(traceback.format_exc())
                failed_queries += 1
            
            # Add a brief pause between queries to be respectful
            if i < len(search_terms):
                logger.info(f"\n⏳ Pausing 2 seconds before next search term...")
                await asyncio.sleep(2)
        
        # Campaign summary
        campaign_end = datetime.now()
        campaign_duration = (campaign_end - campaign_start).total_seconds() / 60
        
        print("\n" + "="*60)
        print("🎉 SEARCH TERMS CAMPAIGN COMPLETED!")
        print("="*60)
        print(f"⏱️  Total Duration: {campaign_duration:.1f} minutes")
        print(f"📊 Search Terms Processed: {len(search_terms)}")
        print(f"✅ Successful: {successful_queries}")
        print(f"❌ Failed: {failed_queries}")
        print(f"💰 Total Leads Found: {total_leads}")
        if successful_queries > 0:
            print(f"📊 Average: {total_leads/successful_queries:.1f} leads per search term")
            print(f"⚡ Speed: {successful_queries/campaign_duration:.2f} searches/minute")
        print("="*60)
        
        logger.info("🏁 Campaign execution complete!")

    
    async def _process_single_query_task(self, query_config: Dict, index: int, total: int) -> Dict:
        """Process a single query as an async task"""
        try:
            logger.info(f"⚡ [{index}/{total}] Starting: {query_config['niche']} - {query_config['location']}")
            
            # Mark as running
            self.query_manager.mark_query_running(query_config['id'])
            
            # Run the pipeline for this specific query
            results = await self.run_full_pipeline(
                query_config['query_string'],
                query_config['max_pages']
            )
            
            if results['success']:
                # Mark as completed
                self.query_manager.mark_query_completed(
                    query_config['id'], 
                    results['valid_leads'],
                    results.get('duration_minutes', 0)
                )
                
                logger.info(f"✅ [{index}/{total}] {query_config['niche']}: {results['valid_leads']} leads in {results.get('duration_minutes', 0):.1f}min")
                return {
                    'success': True,
                    'leads': results['valid_leads'],
                    'niche': query_config['niche']
                }
            else:
                # Mark as failed
                error_msg = results.get('error', 'Unknown error')
                self.query_manager.mark_query_failed(query_config['id'], error_msg)
                logger.error(f"❌ [{index}/{total}] {query_config['niche']} failed: {error_msg}")
                return {'success': False, 'leads': 0, 'niche': query_config['niche']}
                
        except Exception as e:
            logger.error(f"❌ [{index}/{total}] {query_config['niche']} exception: {e}")
            self.query_manager.mark_query_failed(query_config['id'], str(e))
            return {'success': False, 'leads': 0, 'niche': query_config['niche']}
    
    async def _run_parallel_campaign(self, pending_queries: List, max_concurrent: int) -> Dict:
        """Process queries in parallel batches"""
        total_queries = len(pending_queries)
        successful_queries = 0
        failed_queries = 0
        total_leads = 0
        
        # Process in batches
        for batch_start in range(0, total_queries, max_concurrent):
            batch_end = min(batch_start + max_concurrent, total_queries)
            batch = pending_queries[batch_start:batch_end]
            
            logger.info(f"\n{'='*60}")
            logger.info(f"⚡ BATCH {batch_start//max_concurrent + 1}: Processing queries {batch_start+1}-{batch_end} in parallel")
            logger.info(f"{'='*60}")
            
            # Create tasks for this batch
            tasks = []
            for idx, query_config in enumerate(batch, start=batch_start+1):
                task = self._process_single_query_task(query_config, idx, total_queries)
                tasks.append(task)
            
            # Run batch in parallel
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Aggregate results
            for result in batch_results:
                if isinstance(result, Exception):
                    failed_queries += 1
                    logger.error(f"❌ Task exception: {result}")
                elif result.get('success'):
                    successful_queries += 1
                    total_leads += result.get('leads', 0)
                else:
                    failed_queries += 1
            
            logger.info(f"✅ Batch {batch_start//max_concurrent + 1} completed: {len([r for r in batch_results if isinstance(r, dict) and r.get('success')])} successful")
        
        return {
            'successful': successful_queries,
            'failed': failed_queries,
            'total_leads': total_leads
        }


async def main():
    """Main function for direct execution"""
    pipeline = LeadGenerationPipeline()
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "--test":
            # Test run with limited scope
            await pipeline.test_pipeline()
        
        elif command == "--search-terms":
            # Run from 'search term.csv' file
            await pipeline.run_from_search_terms_csv()
            
        elif command == "--campaign":
            # Run automated campaign from queries.csv
            priority = None
            parallel = False
            max_concurrent = 3
            
            # Parse additional arguments
            for i in range(2, len(sys.argv)):
                arg = sys.argv[i].lower()
                if arg in ['high', 'medium', 'low']:
                    priority = arg
                elif arg == '--parallel':
                    parallel = True
                elif arg.startswith('--concurrent='):
                    try:
                        max_concurrent = int(arg.split('=')[1])
                    except:
                        logger.warning(f"Invalid --concurrent value: {arg}, using default: 3")
            
            await pipeline.run_automated_campaign(
                priority=priority, 
                parallel=parallel, 
                max_concurrent=max_concurrent
            )
            
        elif command == "--status":
            # Show query status
            pipeline.query_manager.print_status_summary()
            
        elif command == "--reset-failed":
            # Reset all failed queries to pending
            pipeline.query_manager.reset_all_failed()
            print("✅ All failed queries reset to pending")
        
        elif command == "--clear-cache":
            # Clear all cache
            if pipeline.scraper.cache:
                deleted = pipeline.scraper.cache.clear_cache()
                print(f"✅ Cleared {deleted} cache files")
            else:
                print("⚠️  Caching is disabled")
        
        elif command == "--cache-stats":
            # Show cache statistics
            if pipeline.scraper.cache:
                pipeline.scraper.cache.print_cache_stats()
            else:
                print("⚠️  Caching is disabled")
            
        elif command == "--help":
            print("\n" + "="*60)
            print("LEAD GENERATION PIPELINE - Command Options")
            print("="*60)
            print("\nUsage: python lead_generation_pipeline.py [COMMAND] [OPTIONS]")
            print("\nCommands:")
            print("  --test              Run test pipeline (limited scope)")
            print("  --search-terms      Run from 'search term.csv' file (SEQUENTIAL)")
            print("  --campaign          Run all pending queries from queries.csv")
            print("  --campaign high     Run only high priority queries")
            print("  --campaign medium   Run only medium priority queries")
            print("  --campaign --parallel  Run all queries in parallel (3 concurrent)")
            print("  --campaign high --parallel  Run high priority queries in parallel")
            print("  --campaign --parallel --concurrent=5  Set concurrent limit")
            print("  --status            Show campaign status summary")
            print("  --reset-failed      Reset all failed queries to pending")
            print("  --cache-stats       Show cache statistics")
            print("  --clear-cache       Clear all cached data")
            print("  --help              Show this help message")
            print("  (no command)        Run from 'search term.csv' (default)")
            print("\nNew CSV Format (search term.csv):")
            print("  📄 Columns: site, Niche Name, city")
            print("  📝 Query Format: site:[site] \"[Niche Name]\" AND (\"[city]\") AND (emails)")
            print("  🔄 Processes: One row at a time, sequentially")
            print("  💡 Example row: instagram.com, AI, Edmonton")
            print("\nExamples:")
            print("  python lead_generation_pipeline.py")
            print("  python lead_generation_pipeline.py --search-terms")
            print("  python lead_generation_pipeline.py --campaign high")
            print("  python lead_generation_pipeline.py --campaign --parallel")
            print("  python lead_generation_pipeline.py --campaign high --parallel --concurrent=5")
            print("  python lead_generation_pipeline.py --status")
            print("  python lead_generation_pipeline.py --cache-stats")
            print("\nParallel Mode:")
            print("  ⚡ Processes multiple queries simultaneously")
            print("  ⚡ 3-10x faster than sequential mode")
            print("  ⚡ Default: 3 concurrent queries")
            print("  ⚡ Adjust with --concurrent=N (recommended: 3-5)")
            print("\nSmart Caching:")
            print("  💾 Automatically caches scraping results")
            print("  💰 90% cost reduction for repeat queries")
            print("  ⏰ Default TTL: 24 hours")
            print("  🔧 Configure: Set CACHE_ENABLED=false to disable")
            print("  🔧 Configure: Set CACHE_TTL_HOURS=48 for custom expiration")
            print("\nRate Limiting:")
            print("  ⏱️  Intelligent rate management prevents blocks")
            print("  🛡️  Exponential backoff on errors")
            print("  🔄 Adaptive delays maintain maximum safe speed")
            print("  🔧 Configure: Set SCRAPER_RATE_LIMIT=30 (requests/min)")
            print("  🔧 Configure: Set API_RATE_LIMIT=20 (requests/min)")
            print("\nLead Enrichment:")
            print("  🔍 AI-powered business intelligence extraction")
            print("  📊 Adds: business size, decision maker, services, pricing")
            print("  💡 Enriches leads with deeper insights")
            print("  🔧 Configure: Set LEAD_ENRICHMENT_ENABLED=true to enable")
            print("  ⚠️  Note: Increases API calls (3-5 extra per lead)")
            print("\nGlobal Deduplication:")
            print("  🔍 Tracks duplicates across all niches automatically")
            print("  📊 Adds: is_duplicate, duplicate_in_niches, total_appearances")
            print("  🔗 Identifies cross-niche leads (appear in multiple niches)")
            print("  💡 Prevents duplicate outreach and merges lead data")
            print("  ✅ Always enabled - no configuration needed")
            print("="*60 + "\n")
        else:
            print(f"❌ Unknown command: {command}")
            print("Run with --help to see available commands")
    else:
        # No arguments - run from search term.csv by default
        logger.info("📋 No command specified, running from 'search term.csv'")
        await pipeline.run_from_search_terms_csv()


if __name__ == "__main__":
    asyncio.run(main())
