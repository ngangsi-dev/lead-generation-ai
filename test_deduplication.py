"""
Quick test script to demonstrate global deduplication capabilities
"""

from global_deduplicator import GlobalDeduplicator
import pandas as pd

def main():
    print("\n" + "="*60)
    print("🔍 GLOBAL DEDUPLICATION SYSTEM - QUICK DEMO")
    print("="*60 + "\n")
    
    # Initialize deduplicator
    dedup = GlobalDeduplicator()
    
    # 1. Print current statistics
    print("📊 Current Database Statistics:")
    print("-" * 60)
    dedup.print_statistics()
    
    # 2. Get cross-niche leads
    print("\n🔗 Cross-Niche Lead Analysis:")
    print("-" * 60)
    cross_niche = dedup.get_cross_niche_leads()
    
    if cross_niche:
        print(f"Found {len(cross_niche)} leads appearing in multiple niches:")
        for lead in cross_niche[:5]:  # Show top 5
            print(f"  • {lead['email']}")
            print(f"    Niches: {', '.join(lead['niches'])}")
            print(f"    Total appearances: {lead['niche_count']}")
            print()
    else:
        print("No cross-niche leads found yet.")
        print("💡 Tip: Run campaigns in multiple related niches to discover cross-niche leads!")
    
    # 3. Sample duplicate check
    print("\n🧪 Testing Duplicate Detection:")
    print("-" * 60)
    
    # Load a few real leads for demonstration
    try:
        df = pd.read_csv('./leads_output/leads_contact_1.csv', nrows=3)
        test_leads = df.to_dict('records')
        
        print(f"Testing with {len(test_leads)} sample leads...\n")
        
        checked = dedup.check_duplicates(test_leads, current_niche='test')
        
        for lead in checked:
            email = lead.get('email', 'N/A')
            is_dup = lead.get('is_duplicate', False)
            niches = lead.get('duplicate_in_niches', '')
            
            if is_dup:
                print(f"❌ DUPLICATE: {email}")
                print(f"   Found in: {niches}")
            else:
                print(f"✅ NEW LEAD: {email}")
            print()
            
    except FileNotFoundError:
        print("No existing leads file found. Run a campaign first!")
    
    # 4. Export cross-niche report (if any exist)
    if cross_niche:
        print("\n📄 Exporting Cross-Niche Report:")
        print("-" * 60)
        dedup.export_cross_niche_report("cross_niche_analysis.csv")
        print("✅ Report saved to: leads_output/cross_niche_analysis.csv")
    
    print("\n" + "="*60)
    print("✅ Demo Complete!")
    print("="*60 + "\n")
    
    print("💡 Next Steps:")
    print("  1. Run campaigns in multiple niches")
    print("  2. Review cross-niche patterns")
    print("  3. Filter duplicates before outreach")
    print("  4. Use duplicate data for personalization")
    print()

if __name__ == "__main__":
    main()
