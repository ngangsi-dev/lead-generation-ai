import requests
import json
import re
import time
import asyncio
from typing import List, Dict, Optional
from loguru import logger
import os
from dotenv import load_dotenv
from smart_rate_limiter import SmartRateLimiter

load_dotenv()


class AIDataProcessor:
    """Processes scraped data using DeepSeek AI to extract structured information"""
    
    def __init__(self):
        self.api_key = os.getenv('DEEPSEEK_API_KEY')
        self.base_url = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')
        self.model = "deepseek-chat"
        
        if not self.api_key:
            logger.warning("DeepSeek API key not found. Please set DEEPSEEK_API_KEY in .env file")
        
        # Initialize rate limiter
        api_rate_limit = int(os.getenv('API_RATE_LIMIT', '20'))
        self.rate_limiter = SmartRateLimiter(requests_per_minute=api_rate_limit)
        logger.info(f"⏱️  AI API rate limiter enabled: {api_rate_limit} requests/min")
    
    def extract_contact_info_regex(self, text: str) -> Dict:
        """Fallback regex extraction in case AI fails"""
        result = {
            "name": "",
            "email": "",
            "social_media": "",
            "whatsapp": "",
            "company": "",
            "location": ""
        }
        
        # Email extraction
        email_pattern = r'\b[A-Za-z0-9._%+-]+@(?:gmail|yahoo|outlook)\.com\b'
        emails = re.findall(email_pattern, text, re.IGNORECASE)
        if emails:
            result["email"] = emails[0].lower()
        
        # Phone number extraction (focusing on North American numbers)
        phone_pattern = r'(?:\+1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}'
        phones = re.findall(phone_pattern, text)
        if phones:
            result["whatsapp"] = phones[0]
        
        # Social media handles
        social_pattern = r'@[A-Za-z0-9._]+|(?:instagram|twitter|facebook|linkedin)\.com/[A-Za-z0-9._]+'
        socials = re.findall(social_pattern, text, re.IGNORECASE)
        if socials:
            result["social_media"] = socials[0]
        
        # Canadian locations
        location_pattern = r'\b(?:Toronto|Vancouver|Montreal|Calgary|Ottawa|Edmonton|Winnipeg|Quebec|Hamilton|London|Victoria|Canada|Ontario|Alberta|British Columbia|BC|Quebec|QC|Manitoba|Saskatchewan|Nova Scotia|New Brunswick|Newfoundland|PEI)\b'
        locations = re.findall(location_pattern, text, re.IGNORECASE)
        if locations:
            result["location"] = locations[0]
        
        return result
    
    def create_page_extraction_prompt(self, page_data: Dict) -> str:
        """Creates a prompt for extracting ALL contacts from an entire Google search results page"""
        page_number = page_data.get('page_number', 'Unknown')
        results = page_data.get('results', [])
        page_content = page_data.get('page_content', '')
        
        # Combine all individual result texts
        combined_text = ""
        for i, result in enumerate(results, 1):
            title = result.get('title', '')
            text = result.get('text', '')
            url = result.get('url', '')
            
            combined_text += f"\n--- RESULT {i} ---\n"
            combined_text += f"Title: {title}\n"
            combined_text += f"URL: {url}\n"
            combined_text += f"Content: {text}\n"
        
        # Include a snippet of the full page text to give the model more context
        page_text_snippet = page_content[:4000] if isinstance(page_content, str) else ""

        prompt = f"""
You are processing Google search results page {page_number} containing {len(results)} search results. 
Extract ALL contact information from this ENTIRE page and return a JSON array of contacts.

EXTRACTION RULES:
1. Look for contacts in each individual search result
2. Extract name, email, social_media, whatsapp, company, location for each contact found
3. Only include emails ending with @gmail.com, @yahoo.com, or @outlook.com
4. Return an array of contacts, even if only one contact is found
5. If no contacts found, return an empty array []

OUTPUT FORMAT - Return ONLY a JSON array like this:
[
    {{
        "name": "John Smith",
        "email": "john@gmail.com",
        "social_media": "@johnsmith_coach",
        "whatsapp": "+1-416-555-0123",
        "company": "Smith Coaching",
        "location": "Toronto",
        "source_result_number": 1,
        "source_url": "https://example.com",
        "source_title": "John Smith - Life Coach"
    }},
    {{
        "name": "Jane Doe",
        "email": "jane@yahoo.com",
        "social_media": "linkedin.com/in/janedoe",
        "whatsapp": "",
        "company": "Doe Consulting",
        "location": "Vancouver",
        "source_result_number": 3,
        "source_url": "https://example2.com",
        "source_title": "Jane Doe - Business Coach"
    }}
]

SEARCH RESULTS FROM PAGE {page_number}:
{combined_text[:3000]}

FULL PAGE TEXT SNIPPET (additional context):
{page_text_snippet}

Return ONLY the JSON array, no explanations or additional text.
"""
        return prompt

    async def process_page_with_ai(self, page_data: Dict) -> List[Dict]:
        """Processes an entire search results page with AI - ONE API CALL per page"""
        if not self.api_key:
            logger.warning("No API key available, using regex fallback for entire page")
            return self.extract_contacts_from_page_regex(page_data)
        
        page_number = page_data.get('page_number', 'Unknown')
        results_count = len(page_data.get('results', []))
        
        logger.info(f"📄 Processing page {page_number} with {results_count} results using 1 API call")
        
        prompt = self.create_page_extraction_prompt(page_data)
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "max_tokens": 2000,  # Increased for multiple contacts
            "stream": False
        }
        
        # Apply rate limiting before API call
        await self.rate_limiter.wait_if_needed(f"AI API call for page {page_number}")
        
        try:
            response = requests.post(
                f"{self.base_url}/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=60  # Increased timeout for larger content
            )
            
            if response.status_code == 200:
                # Report success to rate limiter
                self.rate_limiter.report_success()
                
                ai_output = response.json()["choices"][0]["message"]["content"]
                logger.debug(f"AI Response for page {page_number}: {ai_output}")
                
                # Extract JSON array from response
                json_start = ai_output.find('[')
                json_end = ai_output.rfind(']') + 1
                
                if json_start >= 0 and json_end > json_start:
                    json_str = ai_output[json_start:json_end]
                    contacts_array = json.loads(json_str)
                    
                    # If AI returned an empty array, fall back to regex extraction for this page
                    if isinstance(contacts_array, list) and len(contacts_array) == 0:
                        logger.info(f"ℹ️ Page {page_number}: AI returned empty list, using regex fallback")
                        return self.extract_contacts_from_page_regex(page_data)

                    # Validate each contact and add page metadata
                    validated_contacts: List[Dict] = []
                    for contact in contacts_array:
                        if isinstance(contact, dict):
                            validated_contact = self.validate_and_clean_data(contact)
                            validated_contact["page_number"] = page_number
                            validated_contact["processing_timestamp"] = time.time()
                            validated_contacts.append(validated_contact)
                    
                    logger.info(f"✅ Page {page_number}: Extracted {len(validated_contacts)} contacts from {results_count} results")
                    return validated_contacts
                else:
                    logger.warning(f"No JSON array found in AI response for page {page_number}, using regex fallback")
                    return self.extract_contacts_from_page_regex(page_data)
            
            else:
                # Report error to rate limiter for adaptive backoff
                self.rate_limiter.report_error(f"AI API error: {response.status_code}")
                
                logger.error(f"AI API error for page {page_number}: {response.status_code} - {response.text}")
                return self.extract_contacts_from_page_regex(page_data)
                
        except json.JSONDecodeError as e:
            self.rate_limiter.report_error(f"JSON decode error: {str(e)}")
            logger.warning(f"Failed to parse JSON from AI response for page {page_number}: {e}")
            return self.extract_contacts_from_page_regex(page_data)
        except Exception as e:
            self.rate_limiter.report_error(f"AI processing error: {str(e)}")
            logger.error(f"Error processing page {page_number} with AI: {e}")
            return self.extract_contacts_from_page_regex(page_data)

    def extract_contacts_from_page_regex(self, page_data: Dict) -> List[Dict]:
        """Fallback regex extraction for entire page"""
        results = page_data.get('results', [])
        contacts = []
        
        for i, result in enumerate(results, 1):
            text = result.get('text', '')
            contact = self.extract_contact_info_regex(text)
            
            if contact.get('email'):  # Only include if email found
                contact['source_result_number'] = i
                contact['source_url'] = result.get('url', '')
                contact['source_title'] = result.get('title', '')
                contact['page_number'] = page_data.get('page_number', 'Unknown')
                contacts.append(contact)
        
        return contacts

    def create_extraction_prompt(self, search_result: Dict) -> str:
        """Creates a structured prompt for AI extraction (legacy method)"""
        text = search_result.get('text', '')
        title = search_result.get('title', '')
        url = search_result.get('url', '')
        
        prompt = f"""
Extract contact and business information from this Google search result and return ONLY a JSON object with these exact fields:

{{
    "name": "",
    "email": "",
    "social_media": "",
    "whatsapp": "",
    "company": "",
    "location": ""
}}

EXTRACTION RULES:
1. name: Extract the person's full name (first and last name). Look for coach names, founder names, or contact person names.
2. email: Extract email addresses ending with @gmail.com, @yahoo.com, or @outlook.com only
3. social_media: Extract Instagram, Twitter, Facebook, LinkedIn handles or URLs
4. whatsapp: Extract phone numbers (preferably with country code +1 for Canada)
5. company: Extract business/company name, coaching business name, or brand name
6. location: Extract Canadian cities (Toronto, Vancouver, Montreal, etc.) or provinces

SEARCH RESULT DATA:
Title: {title}
URL: {url}
Content: {text[:1500]}

Return ONLY the JSON object, no explanations or additional text.
"""
        return prompt

    async def process_pages_batch(self, pages_data: List[Dict]) -> List[Dict]:
        """NEW METHOD: Processes pages using your efficient approach - 1 API call per page"""
        processed_contacts: List[Dict] = []
        total_pages = len(pages_data)

        if total_pages == 0:
            logger.warning("No pages to process")
            return []

        # Calculate total results across all pages
        total_results = sum(len(page.get('results', [])) for page in pages_data)
        reduction = ((total_results - total_pages) / total_results * 100) if total_results else 0.0
        logger.info(f"🎯 EFFICIENT PAGE-BASED PROCESSING: {total_pages} pages with {total_results} total results")
        logger.info(f"📊 API EFFICIENCY: Will make {total_pages} API calls instead of {total_results} calls (Reduction: {reduction:.1f}%)")

        for i, page_data in enumerate(pages_data, 1):
            page_number = page_data.get('page_number', i)
            results_count = len(page_data.get('results', []))

            logger.info(f"📄 Processing page {i}/{total_pages} (Page {page_number}) with {results_count} results...")

            try:
                # Process entire page with ONE API call
                page_contacts = await self.process_page_with_ai(page_data)
                processed_contacts.extend(page_contacts)

                logger.info(f"✅ Page {i}/{total_pages}: Found {len(page_contacts)} contacts")

                # Small delay between page API calls
                if i < total_pages:
                    time.sleep(1)  # Reduced delay since we're making fewer calls

            except Exception as e:
                logger.error(f"❌ Failed to process page {i}: {e}")
                continue

        # Filter out contacts without email addresses
        valid_contacts = [c for c in processed_contacts if c.get("email")]

        logger.info("🎉 PAGE-BASED PROCESSING COMPLETE:")
        logger.info(f"   📄 Pages processed: {total_pages}")
        logger.info(f"   📊 API calls made: {total_pages} (vs {total_results} individual calls)")
        logger.info(f"   📧 Valid contacts found: {len(valid_contacts)}")
        logger.info(f"   ⚡ Efficiency gain: {reduction:.1f}% fewer API calls")

        return valid_contacts
    
    async def process_with_ai(self, search_result: Dict) -> Dict:
        """Processes a single search result with AI"""
        if not self.api_key:
            logger.warning("No API key available, using regex fallback")
            return self.extract_contact_info_regex(search_result.get('text', ''))
        
        prompt = self.create_extraction_prompt(search_result)
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "max_tokens": 500,
            "stream": False
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                ai_output = response.json()["choices"][0]["message"]["content"]
                logger.debug(f"AI Response: {ai_output}")
                
                # Extract JSON from response
                json_start = ai_output.find('{')
                json_end = ai_output.rfind('}') + 1
                
                if json_start >= 0 and json_end > json_start:
                    json_str = ai_output[json_start:json_end]
                    parsed_data = json.loads(json_str)
                    
                    # Add source information
                    parsed_data["source_url"] = search_result.get("url", "")
                    parsed_data["source_title"] = search_result.get("title", "")
                    
                    # Validate and clean data
                    return self.validate_and_clean_data(parsed_data)
                else:
                    logger.warning("No JSON found in AI response, using regex fallback")
                    return self.extract_contact_info_regex(search_result.get('text', ''))
            
            else:
                logger.error(f"AI API error: {response.status_code} - {response.text}")
                return self.extract_contact_info_regex(search_result.get('text', ''))
                
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON from AI response: {e}")
            return self.extract_contact_info_regex(search_result.get('text', ''))
        except Exception as e:
            logger.error(f"Error processing with AI: {e}")
            return self.extract_contact_info_regex(search_result.get('text', ''))
    
    def validate_and_clean_data(self, data: Dict) -> Dict:
        """Validates and cleans the extracted data"""
        cleaned = {
            "name": "",
            "email": "",
            "social_media": "",
            "whatsapp": "",
            "company": "",
            "location": "",
            "source_url": "",
            "source_title": ""
        }
        
        # Copy and clean each field
        for field in cleaned.keys():
            value = data.get(field, "")
            if isinstance(value, str):
                cleaned[field] = value.strip()
            else:
                cleaned[field] = str(value).strip() if value else ""
        
        # Validate email format
        if cleaned["email"]:
            email_pattern = r'\b[A-Za-z0-9._%+-]+@(?:gmail|yahoo|outlook)\.com\b'
            if not re.match(email_pattern, cleaned["email"], re.IGNORECASE):
                cleaned["email"] = ""
        
        # Clean phone number
        if cleaned["whatsapp"]:
            # Remove common phone formatting
            phone = re.sub(r'[^\d+]', '', cleaned["whatsapp"])
            if len(phone) >= 10:
                cleaned["whatsapp"] = phone
            else:
                cleaned["whatsapp"] = ""
        
        return cleaned
    
    async def process_batch(self, search_results: List[Dict], batch_size: int = 5) -> List[Dict]:
        """Processes multiple search results in batches with improved error handling"""
        processed_results = []
        total_results = len(search_results)
        
        if total_results == 0:
            logger.warning("No search results to process")
            return []
        
        logger.info(f"Processing {total_results} search results with AI...")
        
        total_batches = (total_results + batch_size - 1) // batch_size
        
        for i in range(0, total_results, batch_size):
            batch_num = i // batch_size + 1
            batch = search_results[i:i+batch_size]
            
            logger.info(f"Processing batch {batch_num}/{total_batches} ({len(batch)} items)")
            
            batch_results = []
            for j, result in enumerate(batch):
                try:
                    processed_result = await self.process_with_ai(result)
                    batch_results.append(processed_result)
                    logger.debug(f"Processed item {j+1}/{len(batch)} in batch {batch_num}")
                    
                    # Small delay between requests to avoid rate limiting
                    time.sleep(0.5)
                    
                except Exception as e:
                    logger.warning(f"Failed to process item {j+1} in batch {batch_num}: {e}")
                    # Continue with next item instead of failing entire batch
                    continue
            
            processed_results.extend(batch_results)
            
            # Progress update
            logger.info(f"Completed batch {batch_num}/{total_batches} - {len(batch_results)} items processed successfully")
            
            # Longer delay between batches (only if not the last batch)
            if i + batch_size < total_results:
                logger.info("Waiting between batches...")
                time.sleep(2)
        
        # Filter out results without email addresses
        valid_results = [r for r in processed_results if r.get("email")]
        logger.info(f"Found {len(valid_results)} results with valid email addresses out of {len(processed_results)} processed")
        
        return valid_results


# Example usage
async def main():
    processor = AIDataProcessor()
    
    # Sample search result
    sample_result = {
        "title": "John Smith - Life Coach Toronto",
        "text": "John Smith is a certified life coach in Toronto, Canada. Contact me at john.smith@gmail.com or follow @johnsmith_coach on Instagram. Phone: +1-416-555-0123",
        "url": "https://example.com/john-smith-coach"
    }
    
    result = await processor.process_with_ai(sample_result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
