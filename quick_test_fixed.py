"""
TEST: Quick test of Attribute Scorer with threshold=0.50
"""

import sys, os
sys.path.insert(0, '.')

from preprocessing import read_input
import pandas as pd

print("="*80)
print("QUICK TEST: Attribute Scorer with threshold=0.50")
print("="*80)

files = [['data/ossec/ossec_cup.json', 'data/aminer/aminer_cup.txt']]

print("\n✅ Testing Attribute Scorer (threshold=0.50) on small sample...")
print("   Loading data with use_attribute_scorer=True...")

try:
    groups_adaptive = read_input.read_input(
        files, [5], None, noise=0.0,
        enable_denoising=True,
        use_attribute_scorer=True
    )
    
    adaptive_groups = groups_adaptive[0][5] if len(groups_adaptive[0]) > 5 else []
    adaptive_alerts = sum(len(g.alerts) for g in adaptive_groups) if adaptive_groups else 0
    
    print(f"\n   Result: {len(adaptive_groups)} groups, {adaptive_alerts} alerts")
    
    if adaptive_alerts == 0:
        print("   ❌ Still removing all alerts! Problem persists.")
        print("   Need to investigate further...")
    elif adaptive_alerts < 100:
        print("   ❌ Still removing too many alerts.")
        print("   Try lowering threshold further to 0.40 or 0.30")
    else:
        print("   ✅ Keeping reasonable number of alerts!")
        print("   Threshold fix might be working!")
    
except Exception as e:
    print(f"   ❌ Error: {e}")
    import traceback
    traceback.print_exc()
