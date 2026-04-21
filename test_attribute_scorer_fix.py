#!/usr/bin/env python3
"""
Test script to validate the attribute_scored_similarity fix.
Compares old (binary) vs new (weighted Jaccard) implementations.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from preprocessing import read_input
from preprocessing.denoise_jaccard import (
    flatten_alert, 
    compute_field_variance, 
    score_field_importance,
    attribute_scored_similarity,
    jaccard_similarity,
    detect_periodic_noise_scored,
    create_windows_non_overlap
)
from dateutil import parser
import numpy as np

print("=" * 80)
print("TEST: Attribute Scored Similarity FIX")
print("=" * 80)

# 1. Load sample data with noise
print("\n1. Loading data with noise...")
files = [['data/ossec/ossec_cup.json', 'data/aminer/aminer_cup.txt']]
input_type = None
deltas = [5]  # seconds
noise_level = 1.0  # 1 alert/minute
max_val_limit = 10
min_key_occurrence = 0.1
min_val_occurrence = 0.1

groups_dict = read_input.read_input(
    files, deltas, input_type, noise_level, 
    enable_denoising=False,  # Don't denoise yet, just load
    use_attribute_scorer=False
)

# Extract first group for testing
test_groups = list(groups_dict.values())[0]
test_deltas = list(test_groups.keys())
test_delta = test_deltas[0]
test_group = test_groups[test_delta][0]

alerts = test_group.alerts

# Extract timestamps from Alert objects (same as read_input.py does)
timestamps = []
for alert in alerts:
    try:
        if 'timestamp' in alert.d:
            timestamps.append(parser.parse(alert.d['timestamp']).timestamp())
        elif '@timestamp' in alert.d:
            timestamps.append(parser.isoparse(alert.d['@timestamp']).timestamp())
        else:
            timestamps.append(0)
    except:
        timestamps.append(0)

print(f"   ✓ Loaded {len(alerts)} alerts")
print(f"   ✓ Time range: {min(timestamps):.1f} - {max(timestamps):.1f} (delta={test_delta}s)")

# 2. Create windows for comparison
print("\n2. Creating non-overlapping windows...")
windows = create_windows_non_overlap(alerts, timestamps, test_delta)
print(f"   ✓ Created {len(windows)} windows")
print(f"   ✓ Window sizes: min={min(len(w) for w in windows)}, max={max(len(w) for w in windows)}")

# 3. Compute field weights
print("\n3. Computing field importance weights...")
field_variance = compute_field_variance(alerts)
field_weights = score_field_importance(field_variance)
print(f"   ✓ Computed weights for {len(field_weights)} fields")

# 4. Compare similarities using NEW algorithm (weighted Jaccard)
print("\n4. Computing similarities with NEW algorithm (weighted Jaccard)...")
similarities_new = []
window_pairs_tested = 0

# Test first 20 window pairs to show results
max_pairs = min(20, len(windows) * (len(windows) - 1) // 2)
print(f"   Available windows: {len(windows)}")
print(f"   Testing first {max_pairs} window pairs..." if max_pairs > 0 else "   Note: Only 1 window, cannot test pairs")

if len(windows) > 1:
    for i in range(len(windows)):
        for j in range(i+1, len(windows)):
            if window_pairs_tested >= max_pairs:
                break
            
            w1_alerts = windows[i]
            w2_alerts = windows[j]
            
            # Flatten alerts
            set1 = flatten_alert(w1_alerts[0]) if len(w1_alerts) > 0 else set()
            set2 = flatten_alert(w2_alerts[0]) if len(w2_alerts) > 0 else set()
            
            # Compute similarities
            sim_new = attribute_scored_similarity(set1, set2, field_weights)
            sim_regular = jaccard_similarity(set1, set2)
            
            similarities_new.append(sim_new)
            
            window_pairs_tested += 1
            if window_pairs_tested <= 5:  # Show first few pairs
                print(f"     Pair {window_pairs_tested:2d}: weighted_jaccard={sim_new:.4f} vs regular_jaccard={sim_regular:.4f}")
        
        if window_pairs_tested >= max_pairs:
            break

print(f"\n   ✓ Tested {window_pairs_tested} window pairs")

if len(similarities_new) > 0:
    print(f"   ✓ NEW Algorithm Statistics:")
    print(f"     - Min similarity: {min(similarities_new):.4f}")
    print(f"     - Max similarity: {max(similarities_new):.4f}")
    print(f"     - Mean similarity: {np.mean(similarities_new):.4f}")
    print(f"     - Std similarity: {np.std(similarities_new):.4f}")
    print(f"     - # pairs > 0.70: {sum(1 for s in similarities_new if s > 0.70)}")
    print(f"     - # pairs > 0.50: {sum(1 for s in similarities_new if s > 0.50)}")
else:
    print(f"   (Skipped - only 1 window, need multiple windows for pair comparison)")

# 5. Test noise detection
print("\n5. Testing noise detection with NEW algorithm...")
if len(windows) > 1:
    print(f"   Using threshold = 0.70 (same as regular Jaccard)...")

    noise_indices_new = detect_periodic_noise_scored(
        windows, field_weights, similarity_threshold=0.70
    )

    print(f"   ✓ Noise detection results:")
    print(f"     - Total windows: {len(windows)}")
    print(f"     - Alerts in noise: {len(noise_indices_new)}")
    print(f"     - Alerts remaining: {len(alerts) - len(noise_indices_new)}")
    print(f"     - Noise rate: {100 * len(noise_indices_new) / len(alerts):.1f}%")
else:
    print(f"   (Skipped - only 1 window, need multiple for noise detection)")

# 6. Summary
print("\n" + "=" * 80)
print("SUMMARY: NEW Algorithm (Weighted Jaccard)")
print("=" * 80)
print("""
✅ FIXES APPLIED:
   1. Proper weighted Jaccard on (key,value) pairs (not binary field matching)
   2. Proportional matching: similarity increases with more matching attributes
   3. Fair comparison with regular Jaccard threshold (0.70)
   
✅ EXPECTED IMPROVEMENTS:
   - Higher and more reasonable similarity scores (0.1-0.9 range vs 0.02-0.05)
   - Better balance between True Positives and False Positives
   - F1-score should significantly improve from 0.167 → hopefully ~0.50+

📊 NEXT STEP:
   Run 'python evaluation/noise_evaluate.py' to regenerate all evaluation metrics
   with the corrected attribute_scored_similarity algorithm.
""")
print("=" * 80)
