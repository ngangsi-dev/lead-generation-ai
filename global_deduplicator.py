import pandas as pd
from pathlib import Path
from typing import Dict, List, Set, Optional
from loguru import logger
from collections import defaultdict


class GlobalDeduplicator:
    """Detects and tracks duplicate leads across multiple niches"""
    
    def __init__(self, leads_output_dir: str = "./leads_output", master_file: str = "leads_contact_1.csv"):
        """Initialize global deduplicator
        
        Args:
            leads_output_dir: Directory containing lead CSV files
            master_file: Name of the master CSV file with all leads
        """
        self.leads_dir = Path(leads_output_dir)
        self.master_file = self.leads_dir / master_file
        self.leads_dir.mkdir(exist_ok=True)
        
        # Cache for existing leads
        self._existing_leads_cache = None
        self._cache_valid = False
        
        logger.info(f"🔍 Global deduplicator initialized for: {self.leads_dir}")
    
    def _load_existing_leads(self, force_reload: bool = False) -> Dict[str, Dict]:
        """Load all existing leads from master file
        
        Args:
            force_reload: Force reload from disk even if cache exists
            
        Returns:
            Dictionary mapping email -> lead data
        """
        if self._existing_leads_cache and not force_reload and self._cache_valid:
            return self._existing_leads_cache
        
        existing_leads = {}
        
        if not self.master_file.exists():
            logger.info("📄 No existing master file found - starting fresh")
            self._existing_leads_cache = existing_leads
            self._cache_valid = True
            return existing_leads
        
        try:
            df = pd.read_csv(self.master_file)
            
            for _, row in df.iterrows():
                email = str(row.get('email', '')).lower().strip()
                if email and email != 'nan':
                    # Store all data about this lead
                    lead_data = {
                        'niches': set(),
                        'first_seen': row.get('extraction_timestamp', ''),
                        'source_urls': set(),
                        'data': row.to_dict()
                    }
                    
                    # Get niche information
                    niche = str(row.get('niche', '')).strip()
                    if niche and niche != 'nan':
                        lead_data['niches'].add(niche)
                    
                    # Get source URL
                    source_url = str(row.get('source_url', '')).strip()
                    if source_url and source_url != 'nan':
                        lead_data['source_urls'].add(source_url)
                    
                    if email in existing_leads:
                        # Merge data for duplicate
                        existing_leads[email]['niches'].update(lead_data['niches'])
                        existing_leads[email]['source_urls'].update(lead_data['source_urls'])
                    else:
                        existing_leads[email] = lead_data
            
            logger.info(f"📊 Loaded {len(existing_leads)} existing unique leads from master file")
            
        except Exception as e:
            logger.error(f"Error loading existing leads: {e}")
            existing_leads = {}
        
        self._existing_leads_cache = existing_leads
        self._cache_valid = True
        return existing_leads
    
    def invalidate_cache(self):
        """Invalidate the existing leads cache"""
        self._cache_valid = False
        logger.debug("🔄 Deduplicator cache invalidated")
    
    def check_duplicates(self, new_leads: List[Dict], current_niche: str = "unknown") -> List[Dict]:
        """Check new leads against existing leads and mark duplicates
        
        Args:
            new_leads: List of new lead dictionaries to check
            current_niche: Current niche being processed
            
        Returns:
            List of leads with duplicate information added
        """
        if not new_leads:
            return new_leads
        
        logger.info(f"🔍 Checking {len(new_leads)} new leads for duplicates...")
        
        # Load existing leads
        existing = self._load_existing_leads()
        
        duplicate_count = 0
        new_count = 0
        cross_niche_count = 0
        
        for lead in new_leads:
            email = str(lead.get('email', '')).lower().strip()
            
            if not email or email == 'nan':
                lead['is_duplicate'] = False
                lead['duplicate_in_niches'] = ''
                lead['first_seen_date'] = ''
                lead['total_niche_appearances'] = 1
                continue
            
            if email in existing:
                # This is a duplicate
                existing_lead = existing[email]
                existing_niches = existing_lead['niches']
                
                lead['is_duplicate'] = True
                lead['duplicate_in_niches'] = ', '.join(sorted(existing_niches))
                lead['first_seen_date'] = existing_lead['first_seen']
                lead['total_niche_appearances'] = len(existing_niches) + 1
                
                duplicate_count += 1
                
                # Check if it's cross-niche (appears in different niches)
                if current_niche not in existing_niches and len(existing_niches) > 0:
                    cross_niche_count += 1
                    logger.debug(f"🔗 Cross-niche lead: {email} found in {sorted(existing_niches)}")
            else:
                # This is a new lead
                lead['is_duplicate'] = False
                lead['duplicate_in_niches'] = ''
                lead['first_seen_date'] = ''
                lead['total_niche_appearances'] = 1
                new_count += 1
        
        logger.info(f"✅ Duplicate check complete:")
        logger.info(f"   📍 New leads: {new_count}")
        logger.info(f"   🔁 Duplicates: {duplicate_count}")
        logger.info(f"   🔗 Cross-niche: {cross_niche_count}")
        
        return new_leads
    
    def get_lead_niche_history(self, email: str) -> Optional[Dict]:
        """Get the niche history for a specific lead
        
        Args:
            email: Email address to look up
            
        Returns:
            Dictionary with niche history or None if not found
        """
        existing = self._load_existing_leads()
        email = email.lower().strip()
        
        if email in existing:
            lead_data = existing[email]
            return {
                'email': email,
                'niches': sorted(lead_data['niches']),
                'first_seen': lead_data['first_seen'],
                'source_urls': sorted(lead_data['source_urls']),
                'total_appearances': len(lead_data['niches'])
            }
        
        return None
    
    def get_cross_niche_leads(self) -> List[Dict]:
        """Get all leads that appear in multiple niches
        
        Returns:
            List of leads with their niche appearances
        """
        existing = self._load_existing_leads()
        
        cross_niche = []
        for email, data in existing.items():
            if len(data['niches']) > 1:
                cross_niche.append({
                    'email': email,
                    'niches': sorted(data['niches']),
                    'niche_count': len(data['niches']),
                    'first_seen': data['first_seen']
                })
        
        # Sort by niche count (most appearances first)
        cross_niche.sort(key=lambda x: x['niche_count'], reverse=True)
        
        return cross_niche
    
    def get_duplicate_statistics(self) -> Dict:
        """Get comprehensive duplicate statistics
        
        Returns:
            Dictionary with duplicate statistics
        """
        existing = self._load_existing_leads()
        
        if not existing:
            return {
                'total_unique_leads': 0,
                'single_niche_leads': 0,
                'multi_niche_leads': 0,
                'max_niche_appearances': 0,
                'average_niche_appearances': 0,
                'most_common_niches': []
            }
        
        # Calculate statistics
        single_niche = 0
        multi_niche = 0
        max_appearances = 0
        total_appearances = 0
        niche_counts = defaultdict(int)
        
        for email, data in existing.items():
            niche_count = len(data['niches'])
            total_appearances += niche_count
            
            if niche_count == 1:
                single_niche += 1
            else:
                multi_niche += 1
            
            max_appearances = max(max_appearances, niche_count)
            
            # Count niche frequencies
            for niche in data['niches']:
                niche_counts[niche] += 1
        
        # Get top niches
        most_common = sorted(niche_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return {
            'total_unique_leads': len(existing),
            'single_niche_leads': single_niche,
            'multi_niche_leads': multi_niche,
            'max_niche_appearances': max_appearances,
            'average_niche_appearances': total_appearances / len(existing) if existing else 0,
            'most_common_niches': most_common
        }
    
    def print_statistics(self):
        """Print formatted duplicate statistics"""
        stats = self.get_duplicate_statistics()
        
        print("\n" + "="*60)
        print("🔍 GLOBAL DEDUPLICATION STATISTICS")
        print("="*60)
        print(f"Total Unique Leads: {stats['total_unique_leads']}")
        print(f"Single Niche Leads: {stats['single_niche_leads']} ({stats['single_niche_leads']/stats['total_unique_leads']*100:.1f}%)" if stats['total_unique_leads'] > 0 else "Single Niche Leads: 0")
        print(f"Multi-Niche Leads: {stats['multi_niche_leads']} ({stats['multi_niche_leads']/stats['total_unique_leads']*100:.1f}%)" if stats['total_unique_leads'] > 0 else "Multi-Niche Leads: 0")
        print(f"Max Niche Appearances: {stats['max_niche_appearances']}")
        print(f"Average Appearances: {stats['average_niche_appearances']:.2f}")
        
        if stats['most_common_niches']:
            print("\nMost Common Niches:")
            for niche, count in stats['most_common_niches'][:5]:
                print(f"  {niche}: {count} leads")
        
        print("="*60 + "\n")
    
    def export_cross_niche_report(self, output_file: str = "cross_niche_leads.csv"):
        """Export a report of all cross-niche leads
        
        Args:
            output_file: Name of the output CSV file
        """
        cross_niche = self.get_cross_niche_leads()
        
        if not cross_niche:
            logger.info("No cross-niche leads found")
            return
        
        # Convert to DataFrame
        df = pd.DataFrame(cross_niche)
        df['niches'] = df['niches'].apply(lambda x: ', '.join(x))
        
        # Save to CSV
        output_path = self.leads_dir / output_file
        df.to_csv(output_path, index=False)
        
        logger.info(f"📊 Exported {len(cross_niche)} cross-niche leads to {output_file}")
    
    def merge_duplicate_data(self, leads: List[Dict]) -> List[Dict]:
        """Merge data from duplicate leads, keeping the most complete information
        
        Args:
            leads: List of leads (may contain duplicates)
            
        Returns:
            List of unique leads with merged data
        """
        merged = {}
        
        for lead in leads:
            email = str(lead.get('email', '')).lower().strip()
            
            if not email or email == 'nan':
                continue
            
            if email not in merged:
                merged[email] = lead.copy()
                merged[email]['niches_found'] = {lead.get('niche', 'unknown')}
            else:
                # Merge data, preferring non-empty values
                existing = merged[email]
                existing['niches_found'].add(lead.get('niche', 'unknown'))
                
                for key, value in lead.items():
                    # Skip niche as we're tracking it separately
                    if key == 'niche':
                        continue
                    
                    # Prefer non-empty values
                    if value and (not existing.get(key) or existing.get(key) == ''):
                        existing[key] = value
        
        # Convert niche sets to comma-separated strings
        result = []
        for email, lead in merged.items():
            if 'niches_found' in lead:
                lead['niche'] = ', '.join(sorted(lead['niches_found']))
                del lead['niches_found']
            result.append(lead)
        
        logger.info(f"🔗 Merged {len(leads)} leads into {len(result)} unique leads")
        
        return result


if __name__ == "__main__":
    # Test the global deduplicator
    import os
    
    print("Testing Global Deduplicator...")
    
    # Create test deduplicator
    dedup = GlobalDeduplicator(leads_output_dir="./leads_output")
    
    # Test with sample leads
    test_leads = [
        {
            'name': 'John Smith',
            'email': 'john@test.com',
            'company': 'Test Corp',
            'niche': 'coaching'
        },
        {
            'name': 'Jane Doe',
            'email': 'jane@test.com',
            'company': 'Doe Agency',
            'niche': 'coaching'
        },
        {
            'name': 'John Smith',  # Duplicate
            'email': 'john@test.com',
            'company': 'Test Corp',
            'niche': 'consulting'  # Different niche
        }
    ]
    
    # Check for duplicates
    checked_leads = dedup.check_duplicates(test_leads, current_niche='coaching')
    
    print("\nResults:")
    for lead in checked_leads:
        print(f"Email: {lead['email']}")
        print(f"  Is Duplicate: {lead['is_duplicate']}")
        print(f"  Appears in niches: {lead['duplicate_in_niches']}")
        print(f"  Total appearances: {lead['total_niche_appearances']}")
        print()
    
    # Print statistics
    dedup.print_statistics()
    
    # Test cross-niche report
    cross_niche = dedup.get_cross_niche_leads()
    print(f"Cross-niche leads: {len(cross_niche)}")
