"""
Sample script to demonstrate periodic noise detection using Jaccard similarity.

This shows how to:
1. Load alerts from data files
2. Apply denoising with 3 different window overlapping strategies
3. Compare results
"""

from preprocessing import read_input
from preprocessing import denoise_jaccard
import aggregate_config

# Example usage with your dataset
def sample_denoise():
    # Load alerts from sample files
    files = [['data/ossec/ossec_cup.json']]  # Adjust to your files
    deltas = [60]  # Window size: 60 seconds
    jaccard_threshold = 0.8
    
    # Read raw alerts
    groups_dict = read_input.read_input(files, deltas, 'ossec', 0.0, 'delta', [])
    
    print("=" * 80)
    print("PERIODIC NOISE DETECTION - JACCARD SIMILARITY")
    print("=" * 80)
    
    for file_group_index, delta_dicts in groups_dict.items():
        print(f"\nFile group {file_group_index + 1}:")
        
        for delta, groups in delta_dicts.items():
            # Flatten groups back to alert list
            all_alerts = []
            all_timestamps = []
            for group in groups:
                all_alerts.extend(group.alerts)
                # Reconstruct timestamps from alerts if needed
                # For now, we'll use the original delta grouping
            
            print(f"\n  Delta = {delta}s:")
            print(f"    Total alerts: {len(all_alerts)}")
            
            # This is a simplified example - in practice you'd need raw alert timestamps
            # For now, showing how to structure the denoising call:
            #
            # results = denoise_jaccard.denoise_alerts_all_methods(
            #     all_alerts, 
            #     all_timestamps, 
            #     delta, 
            #     jaccard_threshold
            # )
            #
            # for method, (filtered_alerts, filtered_timestamps, info) in results.items():
            #     print(f"    {method}:")
            #     print(f"      - Removed: {info['num_noise_alerts']} alerts")
            #     print(f"      - Remaining: {len(filtered_alerts)} alerts")
            #     print(f"      - Windows analyzed: {info['num_windows']}")


if __name__ == '__main__':
    sample_denoise()
