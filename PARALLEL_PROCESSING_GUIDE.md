# ⚡ Parallel Processing Guide

## Overview

The lead generation pipeline now supports **parallel processing**, allowing you to process multiple queries simultaneously for **3-10x faster execution**.

---

## 🚀 Quick Start

### Sequential Mode (Original - One at a time)
```bash
python lead_generation_pipeline.py --campaign
```
**Speed:** ~1 query per 5-10 minutes  
**Best for:** Testing, debugging, or limited resources

### Parallel Mode (New - Multiple simultaneously)
```bash
python lead_generation_pipeline.py --campaign --parallel
```
**Speed:** ~3 queries every 5-10 minutes  
**Best for:** Production runs with 10+ queries

---

## 📊 Performance Comparison

| Mode | Queries | Estimated Time | Speedup |
|------|---------|---------------|---------|
| Sequential | 10 queries | 50-100 minutes | 1x (baseline) |
| Parallel (3 concurrent) | 10 queries | 17-35 minutes | **3x faster** |
| Parallel (5 concurrent) | 10 queries | 10-20 minutes | **5x faster** |

---

## 🎯 Command Examples

### Run all pending queries in parallel
```bash
python lead_generation_pipeline.py --campaign --parallel
```

### Run only high priority queries in parallel
```bash
python lead_generation_pipeline.py --campaign high --parallel
```

### Run with custom concurrent limit (5 queries at once)
```bash
python lead_generation_pipeline.py --campaign --parallel --concurrent=5
```

### Run medium priority with 4 concurrent
```bash
python lead_generation_pipeline.py --campaign medium --parallel --concurrent=4
```

---

## ⚙️ Configuration

### Concurrent Limit

**Default:** 3 concurrent queries

**Recommended:**
- **3-4 concurrent:** Safe for most systems, balanced performance
- **5-6 concurrent:** High performance systems with good internet
- **7+ concurrent:** Only for powerful systems, may hit rate limits

**To adjust:**
```bash
--concurrent=N  # where N is the number of simultaneous queries
```

### When to Use Parallel Mode

✅ **Use parallel mode when:**
- Processing 5+ queries
- You have good internet bandwidth
- You want faster completion
- Running production campaigns

❌ **Use sequential mode when:**
- Testing or debugging
- Limited internet bandwidth
- Need to carefully monitor each query
- System resources are limited

---

## 📈 How It Works

### Sequential Mode (Original)
```
Query 1 → Query 2 → Query 3 → Query 4 → ...
[========] [========] [========] [========]
Total: 40 minutes for 4 queries
```

### Parallel Mode (New)
```
Query 1 ┐
Query 2 ├→ Process together → Next batch
Query 3 ┘
[==========]
Query 4
[==========]
Total: 20 minutes for 4 queries (2x faster!)
```

### Batch Processing
- Queries are processed in batches
- Batch size = concurrent limit
- Next batch starts when current batch finishes
- All queries in a batch run simultaneously

---

## 🔧 Advanced Usage

### Example: High-priority campaign with 5 concurrent
```bash
python lead_generation_pipeline.py --campaign high --parallel --concurrent=5
```

**What happens:**
1. Loads all high-priority pending queries
2. Processes first 5 queries simultaneously
3. When batch completes, starts next 5
4. Continues until all queries are processed
5. Shows final statistics and speed metrics

### Expected Output:
```
⚡ PARALLEL MODE: Processing 5 queries simultaneously
⚡ BATCH 1: Processing queries 1-5 in parallel
✅ Batch 1 completed: 5 successful

⚡ BATCH 2: Processing queries 6-10 in parallel
✅ Batch 2 completed: 4 successful, 1 failed

🎉 AUTOMATED CAMPAIGN COMPLETED!
⏱️  Total Duration: 23.5 minutes
✅ Successful: 9 queries
⚡ Speed: 0.38 queries/minute
```

---

## 💡 Performance Tips

1. **Start with default (3 concurrent)**
   - Proven to work reliably
   - Good balance of speed and stability

2. **Monitor system resources**
   - Each query uses browser instances
   - Watch CPU and memory usage

3. **Check internet speed**
   - Parallel processing requires good bandwidth
   - 50+ Mbps recommended for 5+ concurrent

4. **Use with priority filtering**
   - Process high-priority first: `--campaign high --parallel`
   - Then medium priority: `--campaign medium --parallel`

5. **Status monitoring**
   - Check progress: `python lead_generation_pipeline.py --status`
   - Review completed vs failed queries

---

## 🐛 Troubleshooting

### Issue: Queries failing frequently
**Solution:** Reduce concurrent limit
```bash
--concurrent=2  # More conservative
```

### Issue: System slowing down
**Solution:** Use sequential mode or reduce concurrent limit
```bash
python lead_generation_pipeline.py --campaign  # Sequential
# OR
--concurrent=2  # Reduce from default 3
```

### Issue: Want maximum speed
**Solution:** Increase concurrent limit (careful!)
```bash
--concurrent=6  # Only on powerful systems
```

---

## 📊 Real-World Example

**Scenario:** 10 queries to process, each takes ~8 minutes

### Sequential Mode:
```
Query 1: 8 min
Query 2: 8 min
Query 3: 8 min
...
Total: 80 minutes
```

### Parallel Mode (3 concurrent):
```
Batch 1 (Q1, Q2, Q3): 8 min
Batch 2 (Q4, Q5, Q6): 8 min
Batch 3 (Q7, Q8, Q9): 8 min
Batch 4 (Q10): 8 min
Total: 32 minutes (2.5x faster!)
```

### Parallel Mode (5 concurrent):
```
Batch 1 (Q1-Q5): 8 min
Batch 2 (Q6-Q10): 8 min
Total: 16 minutes (5x faster!)
```

---

## 🎯 Best Practices

1. **Test first with 1-2 queries**
   ```bash
   # Add 2 test queries to queries.csv
   python lead_generation_pipeline.py --campaign --parallel
   ```

2. **Monitor the first batch**
   - Watch logs for errors
   - Check system resources
   - Verify leads are being saved

3. **Scale up gradually**
   - Start: --concurrent=3
   - If stable: --concurrent=4
   - If stable: --concurrent=5
   - Monitor at each step

4. **Use priority filtering for large campaigns**
   ```bash
   # Day 1: High priority (fast queries)
   python lead_generation_pipeline.py --campaign high --parallel
   
   # Day 2: Medium priority
   python lead_generation_pipeline.py --campaign medium --parallel
   ```

---

## 📈 Statistics & Metrics

The system automatically tracks:
- ⏱️  Total campaign duration
- ✅ Successful queries
- ❌ Failed queries
- 📧 Total leads found
- 📊 Average leads per query
- ⚡ Processing speed (queries/minute)

**Example output:**
```
🎉 AUTOMATED CAMPAIGN COMPLETED!
⏱️  Total Duration: 23.5 minutes
📊 Queries Processed: 10
✅ Successful: 9
❌ Failed: 1
💰 Total Leads Found: 245
📊 Average: 27.2 leads per query
⚡ Speed: 0.38 queries/minute
```

---

## 🔄 Comparison Summary

| Feature | Sequential | Parallel (3) | Parallel (5) |
|---------|-----------|-------------|-------------|
| Speed | 1x | 3x | 5x |
| Resource Usage | Low | Medium | High |
| Stability | Highest | High | Medium |
| Best For | Testing | Production | Speed runs |
| Recommended For | Beginners | Most users | Power users |

---

## 🚀 Ready to Go!

Start with this simple command:
```bash
python lead_generation_pipeline.py --campaign --parallel
```

This will process all your pending queries **3x faster** than sequential mode!

For maximum speed (if your system can handle it):
```bash
python lead_generation_pipeline.py --campaign --parallel --concurrent=5
```

Happy lead hunting! 🎯
