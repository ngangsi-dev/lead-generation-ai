import os
from pathlib import Path
import glob

def cleanup_leads_folder():
    """Delete all old CSV and JSON files, keeping only leads_contact_1.csv"""
    
    leads_dir = Path("./leads_output")
    
    # Files to keep
    keep_files = ['leads_contact_1.csv']
    
    # Find all files to delete
    all_files = glob.glob(str(leads_dir / "*.*"))
    
    files_to_delete = []
    for file_path in all_files:
        filename = os.path.basename(file_path)
        if filename not in keep_files:
            files_to_delete.append(file_path)
    
    print(f"🗑️  Found {len(files_to_delete)} files to delete")
    print(f"✅ Keeping: leads_contact_1.csv\n")
    
    # Delete files
    deleted_count = 0
    for file_path in files_to_delete:
        try:
            os.remove(file_path)
            deleted_count += 1
        except Exception as e:
            print(f"❌ Failed to delete {os.path.basename(file_path)}: {e}")
    
    print(f"\n✅ Successfully deleted {deleted_count} files")
    print(f"📁 Leads folder now contains only: leads_contact_1.csv")

if __name__ == "__main__":
    cleanup_leads_folder()
