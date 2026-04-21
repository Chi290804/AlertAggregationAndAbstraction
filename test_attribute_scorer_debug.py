"""
DEBUG: Detailed Attribute Scorer Analysis
Find out why TPR=0
"""

import sys, os
sys.path.insert(0, '.')

from preprocessing import read_input, denoise_jaccard
from preprocessing.objects import Alert
from clustering import time_delta_group
import pandas as pd

print("="*80)
print("TEST: Compare Attribute Scorer Similarity with Jaccard")
print("="*80)

# Load a small sample
files = [['data/ossec/ossec_cup.json', 'data/aminer/aminer_cup.txt']]

print("\n1️⃣ Loading baseline (Jaccard) results...")
jaccard_results = pd.read_csv('data/out/noise/non_overlap_noise.txt')
print(f"Jaccard results shape: {jaccard_results.shape}")
print(f"\nJaccard metrics at noise=0.0:")
print(jaccard_results[jaccard_results['noise'] == 0.0])

print("\n2️⃣ Testing Attribute Scorer on live data...")
try:
    # Load with use_attribute_scorer=False (baseline)
    print("  - Loading with use_attribute_scorer=False (Jaccard)...")
    groups_jaccard = read_input.read_input(
        files, [5], None, noise=0.0,
        enable_denoising=True,
        use_attribute_scorer=False
    )
    print("    ✅ Jaccard loading successful")
    
    # Load with use_attribute_scorer=True (adaptive)
    print("  - Loading with use_attribute_scorer=True (Adaptive)...")
    groups_adaptive = read_input.read_input(
        files, [5], None, noise=0.0,
        enable_denoising=True,
        use_attribute_scorer=True
    )
    print("    ✅ Adaptive loading successful")
    
    # Compare results
    jaccard_groups = groups_jaccard[0][5] if len(groups_jaccard[0]) > 5 else []
    adaptive_groups = groups_adaptive[0][5] if len(groups_adaptive[0]) > 5 else []
    
    print(f"\n  Jaccard:  {len(jaccard_groups)} groups")
    print(f"  Adaptive: {len(adaptive_groups)} groups")
    print(f"  Difference: {len(adaptive_groups) - len(jaccard_groups):+d} groups")
    
    if len(jaccard_groups) > 0:
        jaccard_alerts = sum(len(g.alerts) for g in jaccard_groups)
        adaptive_alerts = sum(len(g.alerts) for g in adaptive_groups)
        print(f"\n  Jaccard:  {jaccard_alerts} total alerts")
        print(f"  Adaptive: {adaptive_alerts} total alerts")
        print(f"  Difference: {adaptive_alerts - jaccard_alerts:+d} alerts")
        
        if adaptive_alerts == 0:
            print("\n  ⚠️ WARNING: Adaptive Scorer removed ALL alerts! This is the bug!")
            print("     Possible causes:")
            print("     1. Similarity threshold (0.70) is TOO HIGH")
            print("     2. All windows are being marked as noise")
            print("     3. Weight normalization is broken")
        elif adaptive_alerts < jaccard_alerts:
            print(f"\n  ℹ️ Adaptive removed {jaccard_alerts - adaptive_alerts} more alerts")
        else:
            print(f"\n  ℹ️ Adaptive kept {adaptive_alerts - jaccard_alerts} more alerts")
    
except Exception as e:
    print(f"  ❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*80)
print("RECOMMENDATION:")
print("="*80)
print("""
If Adaptive Scorer is removing too many alerts (TPR=0):

FIX #1: Lower the similarity threshold from 0.70 to 0.50
├─ Location: preprocessing/denoise_jaccard.py, line ~481
├─ Change: adaptive_threshold = 0.70 → 0.50
└─ Reason: threshold might be too strict for weighted similarity

FIX #2: Check if field_weights are computed correctly
├─ Add debug output to see top weighted fields
├─ Verify that stable fields have HIGH weight
├─ Verify that variable fields have LOW weight

FIX #3: Normalize weights differently
├─ Current: weight = (1 - variance)
├─ Option: weight = (1 - variance)^2 to emphasize stable fields
└─ Or: weight = 2^(1-variance) to exponentially favor stable fields
""")
