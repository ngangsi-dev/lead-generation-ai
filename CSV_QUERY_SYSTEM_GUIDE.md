# CSV Query System - Quick Start Guide

## ✅ Implementation Complete!

The CSV Query System has been successfully implemented for full automation of your lead generation campaigns.

---

## 📁 New Files Created

1. **`queries.csv`** - Your query configuration file
2. **`query_manager.py`** - Query management system
3. **`CSV_QUERY_SYSTEM_GUIDE.md`** - This guide

---

## 🚀 How It Works

### 1. **Define Queries in CSV**

Edit `queries.csv` to add your target niches and locations:

```csv
niche,location,platform,priority,status,max_pages,notes
AI,Louisiana,instagram.com,high,pending,999999,AI businesses
life coach,California,instagram.com,high,pending,999999,Life coaches
startups,Hawaii,instagram.com,high,pending,999999,Hawaiian startups
```

**Columns:**
- `niche` - Business niche (e.g., "AI", "life coach", "fitness trainer")
- `location` - Target location (e.g., "Louisiana", "California", "New York")
- `platform` - Social platform (e.g., "instagram.com", "linkedin.com", "facebook.com")
- `priority` - Query priority: high, medium, or low
- `status` - Query status: pending, running, completed, or failed
- `max_pages` - Max pages to scrape (use 999999 for exhaustive)
- `notes` - Your notes about this query

### 2. **Run Automated Campaign**

```bash
# Run ALL pending queries
python lead_generation_pipeline.py --campaign

# Run only HIGH priority queries
python lead_generation_pipeline.py --campaign high

# Run only MEDIUM priority queries
python lead_generation_pipeline.py --campaign medium
```

### 3. **Monitor Progress**

```bash
# Check campaign status
python lead_generation_pipeline.py --status
```

**Output:**
```
📊 QUERY CAMPAIGN STATUS SUMMARY
==================================================
Total Queries: 10
  ⏳ Pending: 5
  🏃 Running: 1
  ✅ Completed: 3
  ❌ Failed: 1

By Priority:
  🔥 High: 6
  📌 Medium: 3
  ❄️  Low: 1

💰 Total Leads Found: 847
==================================================
```

---

## 📝 Command Reference

### **All Available Commands:**

```bash
# Run automated campaign
python lead_generation_pipeline.py --campaign

# Run high priority queries only
python lead_generation_pipeline.py --campaign high

# Check status
python lead_generation_pipeline.py --status

# Reset failed queries to pending
python lead_generation_pipeline.py --reset-failed

# Test run (3 pages only)
python lead_generation_pipeline.py --test

# Show help
python lead_generation_pipeline.py --help

# Run single default query (from .env)
python lead_generation_pipeline.py
```

---

## 🎯 Workflow Examples

### **Example 1: Set Up & Run Campaign**

```bash
# Step 1: Edit queries.csv with your target niches
nano queries.csv  # or open in Excel

# Step 2: Check what will run
python lead_generation_pipeline.py --status

# Step 3: Run the campaign
python lead_generation_pipeline.py --campaign

# Step 4: Monitor progress (in another terminal)
watch -n 30 "python lead_generation_pipeline.py --status"
```

### **Example 2: Run High Priority First**

```bash
# Run only high priority queries
python lead_generation_pipeline.py --campaign high

# Then run medium priority
python lead_generation_pipeline.py --campaign medium

# Finally run low priority
python lead_generation_pipeline.py --campaign low
```

### **Example 3: Handle Failed Queries**

```bash
# Check status
python lead_generation_pipeline.py --status

# See which queries failed (check queries.csv)
cat queries.csv | grep "failed"

# Reset failed queries to try again
python lead_generation_pipeline.py --reset-failed

# Run campaign again
python lead_generation_pipeline.py --campaign
```

---

## 📊 Query Status Tracking

The system automatically tracks:

- ✅ **Completed queries** - Marked with completion date and results count
- ❌ **Failed queries** - Marked with error message
- 🏃 **Running queries** - Marked with start date
- ⏳ **Pending queries** - Waiting to run

All status updates are saved in `queries.csv` automatically!

---

## 🔄 Managing Queries

### **Add New Query**

Open `queries.csv` and add a new row:

```csv
yoga instructor,Miami,instagram.com,high,pending,999999,Miami yoga instructors
```

### **Edit Existing Query**

Open `queries.csv` and modify any field directly.

### **Reset Query**

Change status from `completed` or `failed` back to `pending`:

```csv
# Before:
AI,Louisiana,instagram.com,high,completed,999999,AI businesses

# After:
AI,Louisiana,instagram.com,high,pending,999999,AI businesses
```

### **Delete Query**

Simply delete the row from `queries.csv`.

---

## 💡 Pro Tips

### **1. Organize by Priority**

Use priorities to control execution order:
- **High**: Hot markets, high-value niches
- **Medium**: Standard campaigns
- **Low**: Test queries, experimental niches

### **2. Run Overnight**

Set up high-priority queries and run overnight:

```bash
# Run high priority queries in background
nohup python lead_generation_pipeline.py --campaign high > campaign.log 2>&1 &

# Check progress
tail -f campaign.log
```

### **3. Batch Processing**

Group similar queries together for efficient processing:

```csv
life coach,California,instagram.com,high,pending,999999,CA coaches
life coach,Texas,instagram.com,high,pending,999999,TX coaches
life coach,Florida,instagram.com,high,pending,999999,FL coaches
```

### **4. Track Results**

Each completed query shows:
- Number of leads found
- Duration in minutes
- Completion timestamp
- Niche-specific CSV file created

### **5. Automated Scheduling**

Combine with cron for fully automated campaigns:

```bash
# Edit crontab
crontab -e

# Run campaign daily at 2 AM
0 2 * * * cd /path/to/lead-generator && python lead_generation_pipeline.py --campaign >> campaign.log 2>&1
```

---

## 🎉 What You've Achieved

With the CSV Query System, you now have:

✅ **Full Automation** - Set up hundreds of queries and walk away  
✅ **Priority Management** - Control execution order  
✅ **Status Tracking** - Know exactly what's running, completed, or failed  
✅ **Easy Configuration** - Manage everything in a simple CSV file  
✅ **Scalability** - Handle unlimited niches and locations  
✅ **Flexibility** - Run all queries or filter by priority  

---

## 📂 File Organization

After running campaigns, your structure will be:

```
lead GENERATOR/
├── queries.csv                    # Your query configuration
├── query_manager.py              # Query management system
├── lead_generation_pipeline.py   # Main pipeline (updated)
├── leads_output/
│   ├── ai.csv                    # AI niche leads
│   ├── life_coach.csv            # Life coach leads
│   ├── startups.csv              # Startup leads
│   └── ...                       # One file per niche
```

---

## 🆘 Troubleshooting

### **No pending queries found**

- Check if `queries.csv` exists
- Verify status column is set to "pending"
- Run `python lead_generation_pipeline.py --status` to see current state

### **Query keeps failing**

- Check error message in `queries.csv`
- Verify search query is valid
- Test manually with `python lead_generation_pipeline.py --test`
- Reset and try again: `python lead_generation_pipeline.py --reset-failed`

### **Campaign is too slow**

- Reduce `max_pages` for faster completion
- Run high priority queries first
- Consider splitting large queries into smaller batches

---

## 🚀 Next Steps

1. ✅ Edit `queries.csv` with your target niches
2. ✅ Run `python lead_generation_pipeline.py --status` to verify
3. ✅ Start your first campaign: `python lead_generation_pipeline.py --campaign`
4. ✅ Monitor progress and enjoy automated lead generation!

---

**Congratulations! Your lead generation system is now fully automated!** 🎉
