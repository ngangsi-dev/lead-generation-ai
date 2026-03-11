import pandas as pd
import os
import csv
from datetime import datetime
from typing import List, Dict
import json
from pathlib import Path


class CSVExporter:
    """Handles exporting processed lead data to CSV format"""
    
    def __init__(self, output_dir: str = "./leads_output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Define the standard column order
        self.columns = [
            'name',
            'email', 
            'company',
            'location',
            'social_media',
            'whatsapp',
            'source_url',
            'source_title',
            'niche',
            'extraction_timestamp',
            # Enrichment fields (optional)
            'business_size',
            'decision_maker_title',
            'business_description',
            'services_offered',
            'estimated_followers',
            'engagement_level',
            'pricing_visible',
            'pricing_amount',
            'competitors_mentioned',
            'enrichment_status',
            # Deduplication fields
            'is_duplicate',
            'duplicate_in_niches',
            'first_seen_date',
            'total_niche_appearances'
        ]
    
    def clean_and_deduplicate(self, data: List[Dict]) -> pd.DataFrame:
        """Cleans and deduplicates the lead data"""
        if not data:
            return pd.DataFrame(columns=self.columns)
        
        # Convert to DataFrame
        df = pd.DataFrame(data)
        
        # Add timestamp
        df['extraction_timestamp'] = datetime.now().isoformat()
        
        # Ensure all required columns exist
        for col in self.columns:
            if col not in df.columns:
                df[col] = ""
        
        # Clean email addresses
        if 'email' in df.columns:
            df['email'] = df['email'].str.lower().str.strip()
            # Remove rows without valid emails
            df = df[df['email'].str.contains(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', na=False)]
            # Filter for target email providers (fix regex warning)
            df = df[df['email'].str.contains(r'@(?:gmail|yahoo|outlook)\.com$', na=False)]
        
        # Clean phone numbers
        if 'whatsapp' in df.columns:
            df['whatsapp'] = df['whatsapp'].astype(str).str.replace(r'[^\d+]', '', regex=True)
            df['whatsapp'] = df['whatsapp'].replace('', pd.NA)
        
        # Clean names
        if 'name' in df.columns:
            df['name'] = df['name'].str.strip()
            df['name'] = df['name'].replace('', pd.NA)
        
        # Remove duplicates based on email (primary key)
        df = df.drop_duplicates(subset=['email'], keep='first')
        
        # Reorder columns
        df = df[self.columns]
        
        return df
    
    def export_to_csv(self, data: List[Dict], filename_prefix: str = "leads") -> str:
        """Exports data to CSV file with timestamp"""
        df = self.clean_and_deduplicate(data)
        
        if df.empty:
            print("No valid data to export")
            return ""
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{filename_prefix}_{timestamp}.csv"
        filepath = self.output_dir / filename
        
        # Export to CSV
        df.to_csv(filepath, index=False, encoding='utf-8')
        
        # Create summary
        summary = {
            "total_leads": len(df),
            "leads_with_phone": len(df[df['whatsapp'].notna()]),
            "leads_with_social": len(df[df['social_media'].notna()]),
            "unique_companies": len(df[df['company'].notna()]['company'].unique()),
            "export_timestamp": datetime.now().isoformat(),
            "filename": filename
        }
        
        # Save summary
        summary_file = self.output_dir / f"{filename_prefix}_{timestamp}_summary.json"
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        print(f"✅ Exported {len(df)} leads to {filepath}")
        print(f"📊 Summary: {summary['leads_with_phone']} with phone, {summary['leads_with_social']} with social media")
        
        return str(filepath)
    
    def append_to_master_csv(self, data: List[Dict], master_filename: str = "master_leads.csv") -> str:
        """Appends new data to a master CSV file"""
        master_filepath = self.output_dir / master_filename
        
        # Clean new data
        new_df = self.clean_and_deduplicate(data)
        
        if new_df.empty:
            print("No new valid data to append")
            return str(master_filepath)
        
        # Load existing master file if it exists
        if master_filepath.exists():
            try:
                existing_df = pd.read_csv(master_filepath)
            except PermissionError:
                print(f"⚠️  Warning: Cannot access {master_filepath} - file may be open in Excel")
                print("Saving to backup master file instead...")
                master_filepath = self.output_dir / f"master_leads_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                existing_df = pd.DataFrame()
            
            # Combine and deduplicate
            if not existing_df.empty:
                combined_df = pd.concat([existing_df, new_df], ignore_index=True)
                combined_df = combined_df.drop_duplicates(subset=['email'], keep='last')
            else:
                combined_df = new_df
        else:
            combined_df = new_df
        
        # Save updated master file with error handling
        try:
            combined_df.to_csv(master_filepath, index=False, encoding='utf-8')
        except PermissionError:
            backup_filepath = self.output_dir / f"master_leads_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            combined_df.to_csv(backup_filepath, index=False, encoding='utf-8')
            print(f"⚠️  Saved to backup file: {backup_filepath}")
            print("Close Excel and try again to update the main master file")
        
        new_count = len(new_df)
        total_count = len(combined_df)
        
        print(f"✅ Added {new_count} new leads to master file")
        print(f"📊 Master file now contains {total_count} total leads")
        
        return str(master_filepath)
    
    def save_to_master_only(self, data: List[Dict]) -> str:
        """Simplified method - save leads directly to master CSV only"""
        master_filepath = self.output_dir / "master_leads.csv"
        
        # Clean new data
        new_df = self.clean_and_deduplicate(data)
        
        if new_df.empty:
            print("No valid leads to save")
            return str(master_filepath)
        
        # Load existing master file if it exists
        if master_filepath.exists():
            try:
                existing_df = pd.read_csv(master_filepath)
                # Combine and deduplicate
                combined_df = pd.concat([existing_df, new_df], ignore_index=True)
                combined_df = combined_df.drop_duplicates(subset=['email'], keep='last')
            except PermissionError:
                print(f"⚠️  Warning: Cannot access master file - may be open in Excel")
                backup_filepath = self.output_dir / f"master_leads_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                new_df.to_csv(backup_filepath, index=False, encoding='utf-8')
                print(f"💾 Saved to backup: {backup_filepath}")
                return str(backup_filepath)
        else:
            combined_df = new_df
        
        # Save to master file
        try:
            combined_df.to_csv(master_filepath, index=False, encoding='utf-8')
            print(f"✅ Saved {len(new_df)} new leads to master_leads.csv")
            print(f"📊 Total leads in master file: {len(combined_df)}")
        except PermissionError:
            backup_filepath = self.output_dir / f"master_leads_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            combined_df.to_csv(backup_filepath, index=False, encoding='utf-8')
            print(f"⚠️  Saved to backup file: {backup_filepath}")
        
        return str(master_filepath)
    
    def save_to_niche_master(self, data: List[Dict], niche: str) -> str:
        """Save leads to a single persistent master file (appends all leads regardless of niche)"""
        master_filepath = self.output_dir / "leads_contact_1.csv"
        
        # Clean new data
        new_df = self.clean_and_deduplicate(data)
        
        if new_df.empty:
            print(f"No valid leads to save for niche: {niche}")
            return str(master_filepath)
        
        # Add niche column to track source
        new_df['niche'] = niche
        
        # Load existing master file if it exists
        if master_filepath.exists():
            try:
                existing_df = pd.read_csv(master_filepath)
                # Combine and deduplicate
                combined_df = pd.concat([existing_df, new_df], ignore_index=True)
                combined_df = combined_df.drop_duplicates(subset=['email'], keep='last')
            except PermissionError:
                print(f"⚠️  Warning: Cannot access leads_contact_1.csv - file may be open in Excel")
                print(f"❌ Please close the file and try again")
                return str(master_filepath)
        else:
            combined_df = new_df
            print(f"📁 Creating new master file: leads_contact_1.csv")
        
        # Save to single persistent file
        try:
            combined_df.to_csv(master_filepath, index=False, encoding='utf-8')
            print(f"✅ Appended {len(new_df)} new {niche} leads to leads_contact_1.csv")
            print(f"📊 Total leads in master file: {len(combined_df)}")
        except PermissionError:
            print(f"❌ Cannot save to leads_contact_1.csv - file is open in Excel")
            print(f"❌ Please close Excel and try again")
        
        return str(master_filepath)
    
    def create_filtered_exports(self, data: List[Dict]) -> Dict[str, str]:
        """Creates filtered CSV exports based on different criteria"""
        df = self.clean_and_deduplicate(data)
        
        if df.empty:
            return {}
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        exported_files = {}
        
        # Export leads with phone numbers
        phone_df = df[df['whatsapp'].notna()]
        if not phone_df.empty:
            phone_file = self.output_dir / f"leads_with_phone_{timestamp}.csv"
            phone_df.to_csv(phone_file, index=False, encoding='utf-8')
            exported_files['phone'] = str(phone_file)
            print(f"📱 Exported {len(phone_df)} leads with phone numbers")
        
        # Export leads with social media
        social_df = df[df['social_media'].notna()]
        if not social_df.empty:
            social_file = self.output_dir / f"leads_with_social_{timestamp}.csv"
            social_df.to_csv(social_file, index=False, encoding='utf-8')
            exported_files['social'] = str(social_file)
            print(f"📱 Exported {len(social_df)} leads with social media")
        
        # Export by location (if we have location data)
        if 'location' in df.columns and df['location'].notna().any():
            for location in df['location'].dropna().unique():
                location_df = df[df['location'] == location]
                safe_location = "".join(c for c in location if c.isalnum() or c in (' ', '-', '_')).strip()
                location_file = self.output_dir / f"leads_{safe_location}_{timestamp}.csv"
                location_df.to_csv(location_file, index=False, encoding='utf-8')
                exported_files[f'location_{safe_location}'] = str(location_file)
                print(f"📍 Exported {len(location_df)} leads from {location}")
        
        return exported_files
    
    def generate_report(self, data: List[Dict]) -> str:
        """Generates a detailed report of the exported data"""
        df = self.clean_and_deduplicate(data)
        
        if df.empty:
            return "No data to report"
        
        report = []
        report.append(f"LEAD GENERATION REPORT")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("=" * 50)
        
        # Basic statistics
        report.append(f"Total Leads Extracted: {len(df)}")
        report.append(f"Leads with Email: {len(df[df['email'].notna()])}")
        report.append(f"Leads with Phone: {len(df[df['whatsapp'].notna()])}")
        report.append(f"Leads with Social Media: {len(df[df['social_media'].notna()])}")
        report.append("")
        
        # Email provider breakdown
        if 'email' in df.columns:
            email_domains = df['email'].str.extract(r'@([a-zA-Z0-9.-]+)')[0].value_counts()
            report.append("Email Provider Breakdown:")
            for domain, count in email_domains.head().items():
                report.append(f"  {domain}: {count}")
            report.append("")
        
        # Location breakdown
        if 'location' in df.columns and df['location'].notna().any():
            locations = df['location'].value_counts()
            report.append("Location Breakdown:")
            for location, count in locations.head().items():
                report.append(f"  {location}: {count}")
            report.append("")
        
        # Company breakdown (top 10)
        if 'company' in df.columns and df['company'].notna().any():
            companies = df['company'].value_counts()
            report.append("Top Companies:")
            for company, count in companies.head(10).items():
                report.append(f"  {company}: {count}")
        
        report_text = "\n".join(report)
        
        # Save report
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = self.output_dir / f"lead_report_{timestamp}.txt"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_text)
        
        print(f"📋 Report saved to {report_file}")
        return report_text


# Example usage
def main():
    exporter = CSVExporter()
    
    # Sample data
    sample_data = [
        {
            "name": "John Smith",
            "email": "john.smith@gmail.com",
            "company": "Smith Coaching",
            "location": "Toronto",
            "social_media": "@johnsmith_coach",
            "whatsapp": "+14165550123",
            "source_url": "https://example.com/john",
            "source_title": "John Smith - Life Coach"
        },
        {
            "name": "Sarah Johnson",
            "email": "sarah.j@yahoo.com",
            "company": "Wellness by Sarah",
            "location": "Vancouver",
            "social_media": "instagram.com/sarahwellness",
            "whatsapp": "",
            "source_url": "https://example.com/sarah",
            "source_title": "Sarah Johnson - Wellness Coach"
        }
    ]
    
    # Export to CSV
    csv_file = exporter.export_to_csv(sample_data)
    
    # Generate report
    report = exporter.generate_report(sample_data)
    print(report)


if __name__ == "__main__":
    main()
