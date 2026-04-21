"""
DEBUG: Compare Jaccard vs Attribute Scorer
Identify why Attribute Scorer has TPR=0
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from preprocessing import denoise_jaccard
import pandas as pd

# Create simple test case
print("="*80)
print("DEBUG: ATTRIBUTE SCORER ANALYSIS")
print("="*80)

# Load one noise file to inspect
noise_file = 'data/out/noise/non_overlap_noise.txt'
data = pd.read_csv(noise_file)

print("\n📊 Results from JACCARD (current baseline):")
print(data.head(20))

print("\n" + "="*80)
print("Metrics Summary by Attack Type:")
print("="*80)

summary = data.groupby('attack').agg({
    'tpr': ['mean', 'max', 'min'],
    'fpr': ['mean', 'max', 'min'],
    'f1': ['mean', 'max', 'min'],
    'tp': 'sum',
    'fp': 'sum',
    'fn': 'sum',
    'tn': 'sum'
}).round(3)

print(summary)

print("\n" + "="*80)
print("Per Attack Type - At noise=0.0 (baseline):")
print("="*80)

baseline = data[data['noise'] == 0.0].groupby('attack').agg({
    'tp': 'sum',
    'fp': 'sum', 
    'fn': 'sum',
    'tn': 'sum',
    'tpr': 'mean',
    'fpr': 'mean',
    'f1': 'mean'
}).round(3)

print(baseline)

# Now let's check what happens with different window/threshold configs
print("\n" + "="*80)
print("🔍 Checking Similarity Distribution:")
print("="*80)

sim_file = 'data/out/noise/non_overlap_sim_list.txt'
sim_data = pd.read_csv(sim_file)

print(f"\nSimilarity stats:")
print(sim_data['similarity'].describe())

print(f"\nSimilarity by label:")
print(sim_data.groupby('label')['similarity'].agg(['count', 'mean', 'std', 'min', 'max']).round(3))

# Check how many similarities >= 0.8 (the Jaccard threshold)
above_threshold = (sim_data['similarity'] >= 0.3).sum()
print(f"\n✅ Similarities >= 0.3: {above_threshold}/{len(sim_data)} ({100*above_threshold/len(sim_data):.1f}%)")

print("\n" + "="*80)
print("ISSUE ANALYSIS:")
print("="*80)
print("""
If you see TPR=0 with use_attribute_scorer:

Possible causes:
1. ❌ Similarity threshold too HIGH (0.70)
   - Might need 0.50 or 0.60 instead
   
2. ❌ Field variance calculation wrong
   - Check if all fields are being downweighted too much
   
3. ❌ Weight normalization issue
   - Maybe weights sum to 0 or become negative

4. ❌ Similarity formula problem
   - Check if matched weights are being counted correctly

To fix:
1. Lower similarity_threshold from 0.70 to 0.50
2. Check field variance distribution
3. Verify weights are in [0, 1] range
4. Add debug prints to detect_periodic_noise_scored()
""")
