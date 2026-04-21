"""Test script for Adaptive Attribute Scorer implementation"""

import sys
sys.path.insert(0, '.')

from preprocessing import read_input

# Configuration
files = [['data/ossec/ossec_cup.json', 'data/aminer/aminer_cup.txt']]
deltas = [5]
noise_level = 0.0  # Test without noise first

print("="*80)
print("TEST 1: Running with JACCARD (baseline)")
print("="*80)

groups_jaccard = read_input.read_input(
    files=files,
    deltas=deltas,
    input_type=None,
    noise=noise_level,
    enable_denoising=True,
    denoise_method='non_overlap',
    denoise_window=5,
    denoise_threshold=0.8,
    use_attribute_scorer=False  # Use Jaccard
)

print("\n" + "="*80)
print("TEST 2: Running with ATTRIBUTE SCORER (adaptive)")
print("="*80)

groups_adaptive = read_input.read_input(
    files=files,
    deltas=deltas,
    input_type=None,
    noise=noise_level,
    enable_denoising=True,
    denoise_method='non_overlap',
    denoise_window=5,
    denoise_threshold=0.8,
    use_attribute_scorer=True  # Use Adaptive Attribute Scorer
)

# Compare results
print("\n" + "="*80)
print("COMPARISON RESULTS")
print("="*80)

jaccard_groups = groups_jaccard[0][5]  # File 0, delta 5
adaptive_groups = groups_adaptive[0][5]

print(f"\nJACCARD Method:")
print(f"  Total groups: {len(jaccard_groups)}")
print(f"  Total alerts in groups: {sum(len(g.alerts) for g in jaccard_groups)}")

print(f"\nATTRIBUTE SCORER Method:")
print(f"  Total groups: {len(adaptive_groups)}")
print(f"  Total alerts in groups: {sum(len(g.alerts) for g in adaptive_groups)}")

print(f"\nDifference:")
print(f"  Groups: {len(adaptive_groups) - len(jaccard_groups):+d}")
print(f"  Alerts: {sum(len(g.alerts) for g in adaptive_groups) - sum(len(g.alerts) for g in jaccard_groups):+d}")

print("\n" + "="*80)
print("✅ Test completed successfully!")
print("="*80)
