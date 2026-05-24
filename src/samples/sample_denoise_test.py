"""
Test script for Jaccard denoising on real data.

Shows:
1. Loading actual alerts from files
2. Detecting periodic patterns
3. Comparing 3 denoising methods
"""

import sys
from preprocessing import read_input
from preprocessing import denoise_jaccard


def demo_denoising():
    print("=" * 100)
    print("PERIODIC NOISE DETECTION - DEMO")
    print("=" * 100)
    
    # Configuration
    files = [['data/ossec/ossec_cup.json']]
    deltas = [60]  # 60 second windows
    window_size = 60
    jaccard_threshold = 0.8
    
    print(f"\nConfiguration:")
    print(f"  Files: {files}")
    print(f"  Window size: {window_size}s")
    print(f"  Jaccard threshold: {jaccard_threshold}")
    print(f"  Loading alerts...\n")
    
    try:
        # Load raw alerts directly
        from preprocessing import preprocess
        alerts, timestamps = preprocess.read_ossec_full_json(files[0][0])
        
        print(f"Loaded {len(alerts)} alerts from {files[0][0]}")
        print(f"Time range: {min(timestamps)} to {max(timestamps)}")
        print(f"Duration: {max(timestamps) - min(timestamps):.1f} seconds\n")
        
        # Show sample alert structure
        if alerts:
            print("Sample alert flattened representation:")
            sample_flat = denoise_jaccard.flatten_alert(alerts[0])
            for i, item in enumerate(sorted(sample_flat)):
                if i < 10:  # Show first 10 fields
                    print(f"  {item}")
            if len(sample_flat) > 10:
                print(f"  ... and {len(sample_flat) - 10} more fields")
        
        print("\n" + "=" * 100)
        print("TESTING 3 DENOISING METHODS")
        print("=" * 100)
        
        # Test all 3 methods
        methods = {
            'non_overlap': denoise_jaccard.denoise_alerts_non_overlap,
            '50overlap': denoise_jaccard.denoise_alerts_50overlap,
            '75overlap': denoise_jaccard.denoise_alerts_75overlap,
        }
        
        original_count = len(alerts)
        results = {}
        
        for method_name, method_func in methods.items():
            print(f"\n[{method_name.upper()}]")
            filtered_alerts, filtered_timestamps, info = method_func(
                alerts, timestamps, window_size, jaccard_threshold
            )
            
            results[method_name] = (filtered_alerts, filtered_timestamps, info)
            
            print(f"  Windows analyzed: {info['num_windows']}")
            print(f"  Noise alerts removed: {info['num_noise_alerts']} / {original_count}")
            print(f"  Alerts remaining: {len(filtered_alerts)}")
            print(f"  Removal rate: {100.0 * info['num_noise_alerts'] / original_count:.1f}%")
        
        # Show comparison
        print("\n" + "=" * 100)
        print("COMPARISON")
        print("=" * 100 + "\n")
        
        print(f"{'Method':<15} {'Windows':<12} {'Removed':<12} {'Remaining':<12} {'Removal %':<12}")
        print("-" * 70)
        
        for method_name, (filtered, ts, info) in results.items():
            removed = info['num_noise_alerts']
            remaining = len(filtered)
            removal_pct = 100.0 * removed / original_count if original_count > 0 else 0
            print(f"{method_name:<15} {info['num_windows']:<12} {removed:<12} {remaining:<12} {removal_pct:<11.1f}%")
        
        # Analysis
        print("\n" + "=" * 100)
        print("INTERPRETATION")
        print("=" * 100)
        
        print("""
If denoising removes 0 alerts:
  → No clear periodic patterns detected in your data

If denoising removes 10-30% of alerts:
  → Moderate periodic noise present (typical for security data)

If denoising removes >50% of alerts:
  → Very strong periodic patterns (consider reducing Jaccard threshold)

Differences between methods:
  - Non-overlap is fastest, good for large datasets
  - 50% overlap catches edge cases, moderate overhead
  - 75% overlap most thorough but slowest
  
Recommendation:
  1. Start with non_overlap method
  2. If results seem insufficient, try 50overlap
  3. Only use 75overlap if you have time/resources and need high precision
        """)
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    demo_denoising()
