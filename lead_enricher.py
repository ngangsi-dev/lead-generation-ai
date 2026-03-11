import json
import asyncio
from typing import Dict, List, Optional
from loguru import logger
import re


class LeadEnricher:
    """Enriches leads with additional business intelligence using AI"""
    
    ENRICHMENT_PROMPT = """
Analyze this lead and provide enriched business intelligence:

LEAD DATA:
{lead_data}

Extract and infer the following information:
1. Business Size: Classify as one of: solo, small_team, agency, enterprise
2. Decision Maker Title: Identify role like: owner, ceo, founder, manager, director, consultant
3. Business Description: Write a concise one-sentence description of their business
4. Services Offered: List primary services/products as comma-separated values
5. Estimated Follower Count: Approximate their social media following (number)
6. Engagement Level: Assess as: high, medium, or low
7. Pricing Visible: State if pricing is mentioned (yes/no) and amount if available
8. Competitors Mentioned: List any competitors or similar businesses mentioned

Return ONLY a valid JSON object with these exact keys:
{{
    "business_size": "solo|small_team|agency|enterprise",
    "decision_maker_title": "title",
    "business_description": "one sentence description",
    "services_offered": "service1, service2, service3",
    "estimated_followers": number,
    "engagement_level": "high|medium|low",
    "pricing_visible": "yes|no",
    "pricing_amount": "amount if visible, empty string otherwise",
    "competitors_mentioned": "competitor1, competitor2 or empty string"
}}

Return ONLY the JSON object, no explanations or additional text.
"""
    
    def __init__(self, ai_processor, enabled: bool = True):
        """Initialize lead enricher
        
        Args:
            ai_processor: AIDataProcessor instance for making API calls
            enabled: Whether enrichment is enabled (default: True)
        """
        self.ai_processor = ai_processor
        self.enabled = enabled
        self.total_enriched = 0
        self.total_errors = 0
        
        if self.enabled:
            logger.info("🔍 Lead enrichment enabled - will add business intelligence")
        else:
            logger.info("⚠️  Lead enrichment disabled")
    
    def _prepare_lead_data(self, lead: Dict) -> str:
        """Prepare lead data for enrichment prompt
        
        Args:
            lead: Lead dictionary
            
        Returns:
            Formatted lead data string
        """
        # Extract relevant fields for enrichment
        relevant_fields = {
            'name': lead.get('name', ''),
            'email': lead.get('email', ''),
            'company': lead.get('company', ''),
            'location': lead.get('location', ''),
            'social_media': lead.get('social_media', ''),
            'whatsapp': lead.get('whatsapp', ''),
            'source_title': lead.get('source_title', ''),
            'source_url': lead.get('source_url', ''),
            'niche': lead.get('niche', '')
        }
        
        # Remove empty fields
        relevant_fields = {k: v for k, v in relevant_fields.items() if v}
        
        return json.dumps(relevant_fields, indent=2)
    
    def _parse_enrichment_response(self, response: str) -> Optional[Dict]:
        """Parse AI response and extract JSON
        
        Args:
            response: Raw AI response
            
        Returns:
            Parsed enrichment data or None if parsing fails
        """
        try:
            # Find JSON in response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                enrichment_data = json.loads(json_str)
                
                # Validate required fields
                required_fields = [
                    'business_size', 'decision_maker_title', 'business_description',
                    'services_offered', 'estimated_followers', 'engagement_level',
                    'pricing_visible', 'pricing_amount', 'competitors_mentioned'
                ]
                
                # Set defaults for missing fields
                for field in required_fields:
                    if field not in enrichment_data:
                        if field == 'estimated_followers':
                            enrichment_data[field] = 0
                        else:
                            enrichment_data[field] = ''
                
                return enrichment_data
            else:
                logger.warning("No JSON found in enrichment response")
                return None
                
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse enrichment JSON: {e}")
            return None
        except Exception as e:
            logger.error(f"Error parsing enrichment response: {e}")
            return None
    
    def _get_default_enrichment(self) -> Dict:
        """Get default enrichment data when AI fails
        
        Returns:
            Dictionary with empty enrichment fields
        """
        return {
            'business_size': '',
            'decision_maker_title': '',
            'business_description': '',
            'services_offered': '',
            'estimated_followers': 0,
            'engagement_level': '',
            'pricing_visible': 'no',
            'pricing_amount': '',
            'competitors_mentioned': '',
            'enrichment_status': 'failed'
        }
    
    async def enrich_lead(self, lead: Dict) -> Dict:
        """Enrich a single lead with business intelligence
        
        Args:
            lead: Lead dictionary to enrich
            
        Returns:
            Lead dictionary with enrichment data added
        """
        if not self.enabled:
            return lead
        
        try:
            # Prepare lead data for prompt
            lead_data = self._prepare_lead_data(lead)
            
            # Create enrichment prompt
            prompt = self.ENRICHMENT_PROMPT.format(lead_data=lead_data)
            
            # Make AI API call (using existing ai_processor)
            logger.debug(f"Enriching lead: {lead.get('email', 'unknown')}")
            
            # Note: We'll need to add a process_enrichment method to ai_processor
            # For now, we'll use a direct API call approach
            enrichment_response = await self._call_enrichment_api(prompt)
            
            if enrichment_response:
                # Parse response
                enrichment_data = self._parse_enrichment_response(enrichment_response)
                
                if enrichment_data:
                    # Add enrichment data to lead
                    lead.update(enrichment_data)
                    lead['enrichment_status'] = 'success'
                    self.total_enriched += 1
                    
                    logger.info(f"✅ Enriched: {lead.get('company', 'Unknown')} - {enrichment_data.get('business_size', 'unknown')} business")
                else:
                    # Parsing failed, use defaults
                    lead.update(self._get_default_enrichment())
                    self.total_errors += 1
            else:
                # API call failed, use defaults
                lead.update(self._get_default_enrichment())
                self.total_errors += 1
                
        except Exception as e:
            logger.error(f"Error enriching lead: {e}")
            lead.update(self._get_default_enrichment())
            self.total_errors += 1
        
        return lead
    
    async def _call_enrichment_api(self, prompt: str) -> Optional[str]:
        """Make API call for enrichment
        
        Args:
            prompt: Enrichment prompt
            
        Returns:
            AI response or None if failed
        """
        try:
            import requests
            import os
            from dotenv import load_dotenv
            
            load_dotenv()
            
            api_key = os.getenv('DEEPSEEK_API_KEY')
            base_url = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')
            
            if not api_key:
                logger.warning("No API key available for enrichment")
                return None
            
            # Apply rate limiting before API call
            if hasattr(self.ai_processor, 'rate_limiter'):
                await self.ai_processor.rate_limiter.wait_if_needed("Lead enrichment")
            
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": "deepseek-chat",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
                "max_tokens": 500,
                "stream": False
            }
            
            response = requests.post(
                f"{base_url}/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                # Report success to rate limiter
                if hasattr(self.ai_processor, 'rate_limiter'):
                    self.ai_processor.rate_limiter.report_success()
                
                ai_output = response.json()["choices"][0]["message"]["content"]
                return ai_output
            else:
                # Report error to rate limiter
                if hasattr(self.ai_processor, 'rate_limiter'):
                    self.ai_processor.rate_limiter.report_error(f"Enrichment API error: {response.status_code}")
                
                logger.error(f"Enrichment API error: {response.status_code}")
                return None
                
        except Exception as e:
            # Report error to rate limiter
            if hasattr(self.ai_processor, 'rate_limiter'):
                self.ai_processor.rate_limiter.report_error(f"Enrichment error: {str(e)}")
            
            logger.error(f"Enrichment API call failed: {e}")
            return None
    
    async def enrich_leads(self, leads: List[Dict], batch_size: int = 5) -> List[Dict]:
        """Enrich multiple leads in batches
        
        Args:
            leads: List of lead dictionaries
            batch_size: Number of leads to enrich concurrently (default: 5)
            
        Returns:
            List of enriched leads
        """
        if not self.enabled or not leads:
            return leads
        
        logger.info(f"🔍 Enriching {len(leads)} leads with business intelligence...")
        
        enriched_leads = []
        
        # Process in batches to avoid overwhelming the API
        for i in range(0, len(leads), batch_size):
            batch = leads[i:i + batch_size]
            
            # Enrich batch concurrently
            tasks = [self.enrich_lead(lead) for lead in batch]
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Handle results
            for result in batch_results:
                if isinstance(result, Exception):
                    logger.error(f"Batch enrichment error: {result}")
                else:
                    enriched_leads.append(result)
            
            # Progress update
            logger.info(f"📊 Enrichment progress: {len(enriched_leads)}/{len(leads)} leads processed")
        
        # Final statistics
        logger.info(f"✅ Enrichment complete: {self.total_enriched} successful, {self.total_errors} failed")
        
        return enriched_leads
    
    def get_enrichment_fields(self) -> List[str]:
        """Get list of enrichment field names for CSV export
        
        Returns:
            List of field names added by enrichment
        """
        return [
            'business_size',
            'decision_maker_title',
            'business_description',
            'services_offered',
            'estimated_followers',
            'engagement_level',
            'pricing_visible',
            'pricing_amount',
            'competitors_mentioned',
            'enrichment_status'
        ]
    
    def get_statistics(self) -> Dict:
        """Get enrichment statistics
        
        Returns:
            Dictionary with statistics
        """
        total = self.total_enriched + self.total_errors
        success_rate = (self.total_enriched / total * 100) if total > 0 else 0
        
        return {
            'total_enriched': self.total_enriched,
            'total_errors': self.total_errors,
            'total_processed': total,
            'success_rate': success_rate
        }
    
    def print_statistics(self):
        """Print formatted enrichment statistics"""
        stats = self.get_statistics()
        
        print("\n" + "="*50)
        print("🔍 LEAD ENRICHMENT STATISTICS")
        print("="*50)
        print(f"Total Processed: {stats['total_processed']}")
        print(f"Successful: {stats['total_enriched']}")
        print(f"Failed: {stats['total_errors']}")
        print(f"Success Rate: {stats['success_rate']:.1f}%")
        print("="*50 + "\n")


if __name__ == "__main__":
    # Test enrichment module
    async def test_enrichment():
        # Mock AI processor
        class MockAIProcessor:
            pass
        
        # Create enricher
        enricher = LeadEnricher(MockAIProcessor(), enabled=True)
        
        # Test lead
        test_lead = {
            'name': 'John Smith',
            'email': 'john@smithcoaching.com',
            'company': 'Smith Coaching',
            'location': 'Los Angeles, CA',
            'social_media': 'instagram.com/smithcoaching',
            'source_title': 'John Smith - Life Coach & Business Consultant',
            'niche': 'life coach'
        }
        
        print("Testing lead enrichment...")
        print(f"Original lead: {json.dumps(test_lead, indent=2)}")
        
        # Enrich lead
        enriched = await enricher.enrich_lead(test_lead)
        
        print(f"\nEnriched lead: {json.dumps(enriched, indent=2)}")
        
        # Print statistics
        enricher.print_statistics()
    
    # Run test
    asyncio.run(test_enrichment())
