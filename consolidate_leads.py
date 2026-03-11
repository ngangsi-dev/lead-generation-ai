import pandas as pd
from pathlib import Path
import glob

def consolidate_all_leads():
    """Consolidate all existing CSV lead files into leads_contact_1.csv"""
    
    leads_dir = Path("./leads_output")
    output_file = leads_dir / "leads_contact_1.csv"
    
    # Find all CSV files with actual lead data (exclude summaries, backups, etc.)
    csv_files = glob.glob(str(leads_dir / "*.csv"))
    
    # Filter to only lead files (exclude test files, summaries)
    lead_files = [f for f in csv_files if 'leads_' in f or 'ai' in f.lower() or 'master' in f.lower()]
    lead_files = [f for f in lead_files if 'leads_contact_1.csv' not in f]  # Exclude target file
    
    print(f"🔍 Found {len(lead_files)} CSV files to consolidate")
    
    all_leads = []
    
    # Standard columns we expect
    expected_columns = ['name', 'email', 'company', 'location', 'social_media', 
                       'whatsapp', 'source_url', 'source_title', 'extraction_timestamp']
    
    for csv_file in lead_files:
        try:
            df = pd.read_csv(csv_file)
            
            # Skip empty files
            if df.empty:
                continue
            
            # Only include files with email column
            if 'email' not in df.columns:
                continue
                
            # Add missing columns
            for col in expected_columns:
                if col not in df.columns:
                    df[col] = ""
            
            # Try to extract niche from filename if not present
            if 'niche' not in df.columns:
                filename = Path(csv_file).stem
                # Try to extract niche from various filename patterns
                if 'ai_' in filename or filename == 'ai':
                    df['niche'] = 'AI'
                elif 'life_coach' in filename or 'life coach' in filename:
                    df['niche'] = 'life_coach'
                else:
                    df['niche'] = 'unknown'
            
            all_leads.append(df)
            print(f"  ✓ Read {len(df)} leads from {Path(csv_file).name}")
            
        except Exception as e:
            print(f"  ⚠️  Skipped {Path(csv_file).name}: {str(e)}")
            continue
    
    if not all_leads:
        print("❌ No valid lead files found")
        return
    
    # Combine all dataframes
    print("\n📊 Consolidating all leads...")
    combined_df = pd.concat(all_leads, ignore_index=True)
    
    # Ensure columns are in correct order
    column_order = ['name', 'email', 'company', 'location', 'social_media', 
                   'whatsapp', 'source_url', 'source_title', 'niche', 'extraction_timestamp']
    
    # Add any missing columns
    for col in column_order:
        if col not in combined_df.columns:
            combined_df[col] = ""
    
    combined_df = combined_df[column_order]
    
    # Clean email addresses
    combined_df['email'] = combined_df['email'].str.lower().str.strip()
    
    # Remove invalid emails
    combined_df = combined_df[combined_df['email'].str.contains(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', na=False, regex=True)]
    
    # Deduplicate by email (keep last occurrence)
    print(f"🔄 Deduplicating leads...")
    before_dedup = len(combined_df)
    combined_df = combined_df.drop_duplicates(subset=['email'], keep='last')
    after_dedup = len(combined_df)
    
    print(f"  Removed {before_dedup - after_dedup} duplicate emails")
    
    # Save to leads_contact_1.csv
    combined_df.to_csv(output_file, index=False, encoding='utf-8')
    
    print(f"\n✅ Successfully consolidated {after_dedup} unique leads into leads_contact_1.csv")
    print(f"📁 File location: {output_file}")
    
    # Show breakdown by niche
    if 'niche' in combined_df.columns:
        print("\n📊 Breakdown by niche:")
        niche_counts = combined_df['niche'].value_counts()
        for niche, count in niche_counts.items():
            print(f"  {niche}: {count} leads")

if __name__ == "__main__":
    consolidate_all_leads()
