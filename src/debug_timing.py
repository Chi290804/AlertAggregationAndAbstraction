"""Debug script to measure timing of each denoising method"""

import time
import sys
sys.path.insert(0, '.')

from preprocessing import preprocess, denoise_jaccard

# Load sample data
print("Loading test data...")
alerts, timestamps = preprocess.read_ossec_full_json('data/ossec/ossec_cup.json')
print(f"Loaded {len(alerts)} alerts")

delta = 5  # window size in seconds

# Test each method with detailed timing
methods = [
    ('non_overlap', denoise_jaccard.denoise_alerts_non_overlap),
    ('50overlap', denoise_jaccard.denoise_alerts_50overlap),
    ('75overlap', denoise_jaccard.denoise_alerts_75overlap),
]

print(f"\n{'Method':<15} {'Windows':<10} {'Comparisons':<15} {'Time (s)':<10}")
print("=" * 50)

for method_name, denoise_func in methods:
    t_start = time.time()
    filtered_alerts, filtered_timestamps, info = denoise_func(
        alerts, timestamps, delta, jaccard_threshold=0.8
    )
    elapsed = time.time() - t_start
    
    num_windows = info['num_windows']
    num_comparisons = num_windows * (num_windows - 1) // 2
    
    print(f"{method_name:<15} {num_windows:<10} {num_comparisons:<15} {elapsed:<10.4f}")
    print(f"  → Removed {info['num_noise_alerts']} alerts, {len(filtered_alerts)} remaining\n")

print("\nExpected complexity:")
print("- Non-overlap:  O(W²) where W ≈ 42")
print("- 50% overlap:  O(W²) where W ≈ 84 (4x slower)")
print("- 75% overlap:  O(W²) where W ≈ 168 (16x slower)")
