#!/usr/bin/env python3
"""
Query Manager - CSV-based query configuration and automation
Manages lead generation queries from a CSV file for automated campaigns
"""

import pandas as pd
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class QueryManager:
    """Manages queries from CSV file for automated campaign execution"""
    
    def __init__(self, csv_file: str = "queries.csv"):
        self.csv_file = Path(csv_file)
        self.email_domains = ["@gmail.com", "@yahoo.com", "@outlook.com"]
        
        # Ensure CSV file exists
        if not self.csv_file.exists():
            logger.warning(f"Query file {self.csv_file} not found! Creating sample file...")
            self._create_sample_csv()
    
    def _create_sample_csv(self):
        """Create a sample queries CSV file"""
        sample_data = {
            'niche': ['AI', 'life coach'],
            'location': ['Louisiana', 'California'],
            'platform': ['instagram.com', 'instagram.com'],
            'priority': ['high', 'high'],
            'status': ['pending', 'pending'],
            'max_pages': [999999, 999999],
            'notes': ['AI businesses', 'Life coaches']
        }
        
        df = pd.DataFrame(sample_data)
        df.to_csv(self.csv_file, index=False)
        logger.info(f"Created sample query file: {self.csv_file}")
    
    def load_queries(self) -> pd.DataFrame:
        """Load queries from CSV file"""
        try:
            df = pd.read_csv(self.csv_file)
            
            # Ensure required columns exist
            required_columns = ['niche', 'location', 'platform', 'status']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                logger.error(f"Missing required columns: {missing_columns}")
                return pd.DataFrame()
            
            return df
        except Exception as e:
            logger.error(f"Error loading queries: {e}")
            return pd.DataFrame()
    
    def get_pending_queries(self, priority: Optional[str] = None) -> List[Dict]:
        """Get all pending queries, optionally filtered by priority"""
        df = self.load_queries()
        
        if df.empty:
            return []
        
        # Filter for pending status
        pending = df[df['status'] == 'pending'].copy()
        
        # Filter by priority if specified
        if priority:
            pending = pending[pending['priority'] == priority]
        
        # Sort by priority (high -> medium -> low)
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        if 'priority' in pending.columns:
            pending['priority_rank'] = pending['priority'].map(priority_order).fillna(3)
            pending = pending.sort_values('priority_rank')
            pending = pending.drop('priority_rank', axis=1)
        
        queries = []
        for idx, row in pending.iterrows():
            query_dict = {
                'id': idx,
                'niche': row['niche'],
                'location': row['location'], 
                'platform': row['platform'],
                'priority': row.get('priority', 'medium'),
                'notes': row.get('notes', ''),
                'max_pages': int(row.get('max_pages', 999999)),
                'query_string': self._build_query(row['niche'], row['location'], row['platform'])
            }
            queries.append(query_dict)
        
        return queries
    
    def get_query_by_priority(self, priority: str) -> List[Dict]:
        """Get queries by priority level (high, medium, low)"""
        return self.get_pending_queries(priority=priority)
    
    def get_high_priority_queries(self) -> List[Dict]:
        """Get only high priority pending queries"""
        return self.get_query_by_priority('high')
    
    def _build_query(self, niche: str, location: str, platform: str) -> str:
        """Build Google search query string"""
        email_part = " OR ".join([f'"{email}"' for email in self.email_domains])
        return f'site:{platform} "{niche}" AND ("{location}") AND ({email_part})'
    
    def mark_query_completed(self, query_id: int, results_count: int = 0, duration_minutes: float = 0):
        """Mark a query as completed with results"""
        df = self.load_queries()
        
        if df.empty or query_id not in df.index:
            logger.error(f"Query ID {query_id} not found")
            return
        
        df.loc[query_id, 'status'] = 'completed'
        df.loc[query_id, 'completed_date'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        df.loc[query_id, 'results_found'] = results_count
        df.loc[query_id, 'duration_minutes'] = round(duration_minutes, 2)
        
        df.to_csv(self.csv_file, index=False)
        
        logger.info(f"✅ Marked query {query_id} as completed with {results_count} results")
    
    def mark_query_failed(self, query_id: int, error: str):
        """Mark a query as failed with error message"""
        df = self.load_queries()
        
        if df.empty or query_id not in df.index:
            logger.error(f"Query ID {query_id} not found")
            return
        
        df.loc[query_id, 'status'] = 'failed'
        df.loc[query_id, 'error'] = str(error)[:500]  # Limit error message length
        df.loc[query_id, 'failed_date'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        df.to_csv(self.csv_file, index=False)
        
        logger.error(f"❌ Marked query {query_id} as failed: {error}")
    
    def mark_query_running(self, query_id: int):
        """Mark a query as currently running"""
        df = self.load_queries()
        
        if df.empty or query_id not in df.index:
            logger.error(f"Query ID {query_id} not found")
            return
        
        df.loc[query_id, 'status'] = 'running'
        df.loc[query_id, 'started_date'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        df.to_csv(self.csv_file, index=False)
    
    def add_new_query(self, niche: str, location: str, platform: str, 
                      priority: str = "medium", notes: str = "", max_pages: int = 999999):
        """Add a new query to the CSV"""
        df = self.load_queries()
        
        new_row = {
            'niche': niche,
            'location': location,
            'platform': platform,
            'status': 'pending',
            'priority': priority,
            'notes': notes,
            'max_pages': max_pages
        }
        
        # Add empty columns if they exist in the dataframe
        for col in df.columns:
            if col not in new_row:
                new_row[col] = ''
        
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        df.to_csv(self.csv_file, index=False)
        
        logger.info(f"➕ Added new query: {niche} in {location} on {platform}")
    
    def reset_query(self, query_id: int):
        """Reset a query back to pending status"""
        df = self.load_queries()
        
        if df.empty or query_id not in df.index:
            logger.error(f"Query ID {query_id} not found")
            return
        
        df.loc[query_id, 'status'] = 'pending'
        # Clear execution data
        for col in ['completed_date', 'failed_date', 'started_date', 'error', 'results_found', 'duration_minutes']:
            if col in df.columns:
                df.loc[query_id, col] = ''
        
        df.to_csv(self.csv_file, index=False)
        logger.info(f"🔄 Reset query {query_id} to pending")
    
    def reset_all_failed(self):
        """Reset all failed queries back to pending"""
        df = self.load_queries()
        
        if df.empty:
            return
        
        failed_mask = df['status'] == 'failed'
        count = failed_mask.sum()
        
        df.loc[failed_mask, 'status'] = 'pending'
        
        # Clear error data
        for col in ['error', 'failed_date']:
            if col in df.columns:
                df.loc[failed_mask, col] = ''
        
        df.to_csv(self.csv_file, index=False)
        logger.info(f"🔄 Reset {count} failed queries to pending")
    
    def get_status_summary(self) -> Dict:
        """Get summary of query statuses"""
        df = self.load_queries()
        
        if df.empty:
            return {
                'total': 0,
                'pending': 0,
                'running': 0,
                'completed': 0,
                'failed': 0,
                'high_priority': 0,
                'medium_priority': 0,
                'low_priority': 0
            }
        
        summary = {
            'total': len(df),
            'pending': len(df[df['status'] == 'pending']),
            'running': len(df[df['status'] == 'running']),
            'completed': len(df[df['status'] == 'completed']),
            'failed': len(df[df['status'] == 'failed']),
        }
        
        # Priority counts
        if 'priority' in df.columns:
            summary['high_priority'] = len(df[df['priority'] == 'high'])
            summary['medium_priority'] = len(df[df['priority'] == 'medium'])
            summary['low_priority'] = len(df[df['priority'] == 'low'])
        else:
            summary['high_priority'] = 0
            summary['medium_priority'] = 0
            summary['low_priority'] = 0
        
        # Calculate total results found
        if 'results_found' in df.columns:
            completed_df = df[df['status'] == 'completed']
            summary['total_leads_found'] = completed_df['results_found'].fillna(0).sum()
        
        return summary
    
    def print_status_summary(self):
        """Print a formatted status summary"""
        summary = self.get_status_summary()
        
        print("\n" + "="*50)
        print("📊 QUERY CAMPAIGN STATUS SUMMARY")
        print("="*50)
        print(f"Total Queries: {summary['total']}")
        print(f"  ⏳ Pending: {summary['pending']}")
        print(f"  🏃 Running: {summary['running']}")
        print(f"  ✅ Completed: {summary['completed']}")
        print(f"  ❌ Failed: {summary['failed']}")
        print("\nBy Priority:")
        print(f"  🔥 High: {summary['high_priority']}")
        print(f"  📌 Medium: {summary['medium_priority']}")
        print(f"  ❄️  Low: {summary['low_priority']}")
        
        if 'total_leads_found' in summary:
            print(f"\n💰 Total Leads Found: {int(summary['total_leads_found'])}")
        
        print("="*50 + "\n")


if __name__ == "__main__":
    # Example usage
    manager = QueryManager()
    
    print("Testing Query Manager...")
    manager.print_status_summary()
    
    print("\nPending queries:")
    for query in manager.get_pending_queries():
        print(f"  - {query['niche']} in {query['location']} ({query['priority']})")
