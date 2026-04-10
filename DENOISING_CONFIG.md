"""
Configuration for Periodic Noise Denoising

Add these settings to your aggregate_config.py to enable denoising:
"""

# ============================================================================
# DENOISING CONFIGURATION
# ============================================================================

# Enable/disable denoising
denoise_enabled = True

# Jaccard threshold for noise detection (0.0 to 1.0)
# Higher threshold = stricter (fewer alerts marked as noise)
# 0.8 means windows with 80% similarity are considered periodic noise
denoise_jaccard_threshold = 0.8

# Denoising method: choose one of:
#   'non_overlap'  : Non-overlapping windows (stride = window_size)
#   '50overlap'    : 50% overlapping windows (stride = window_size/2)
#   '75overlap'    : 75% overlapping windows (stride = window_size/4)
#   'all'          : Try all 3 methods and return all results
denoise_method = 'non_overlap'  # Recommended: start with non_overlap for efficiency

# Window size for denoising (in seconds)
# Can be set to same delta values or custom value
# If None, will use minimum delta value from deltas list
denoise_window_size = None  # Auto-use minimum delta


# ============================================================================
# USAGE EXAMPLE IN aggregate_config.py
# ============================================================================

"""
# Include in your existing aggregate_config.py:

# Original configuration
files = [
    ['data/ossec/ossec_cup.json'],
    ['data/ossec/ossec_insect.json'],
]
deltas = [60, 120]  # time deltas in seconds

# Add denoising configuration
denoise_enabled = True
denoise_jaccard_threshold = 0.8
denoise_method = 'non_overlap'  # or '50overlap', '75overlap'
denoise_window_size = 60  # seconds (or None to auto-use min delta)

# ... rest of your config
"""


# ============================================================================
# INTEGRATION INTO read_input.py
# ============================================================================

"""
In preprocessing/read_input.py, modify read_input() function:

from preprocessing import denoise_jaccard

def read_input(files, deltas, input_type, noise=0.0, group_strategy='delta', 
               group_type=[], denoise_enabled=False, denoise_threshold=0.8, 
               denoise_method='non_overlap', denoise_window_size=None):
    
    groups_dict = {}
    for filegroup in files:
        alerts = []
        timestamps = []
        
        # ... existing code to read alerts ...
        
        # APPLY DENOISING BEFORE GROUPING
        if denoise_enabled and len(alerts) > 0:
            window_size = denoise_window_size or min(deltas)
            print(f"  Applying Jaccard denoising (method={denoise_method}, "
                  f"window={window_size}s, threshold={denoise_threshold})...")
            
            if denoise_method == 'non_overlap':
                alerts, timestamps, info = denoise_jaccard.denoise_alerts_non_overlap(
                    alerts, timestamps, window_size, denoise_threshold
                )
            elif denoise_method == '50overlap':
                alerts, timestamps, info = denoise_jaccard.denoise_alerts_50overlap(
                    alerts, timestamps, window_size, denoise_threshold
                )
            elif denoise_method == '75overlap':
                alerts, timestamps, info = denoise_jaccard.denoise_alerts_75overlap(
                    alerts, timestamps, window_size, denoise_threshold
                )
            elif denoise_method == 'all':
                results = denoise_jaccard.denoise_alerts_all_methods(
                    alerts, timestamps, window_size, denoise_threshold
                )
                # For now, use non_overlap result
                alerts, timestamps, info = results['non_overlap']
                
                print(f"  Denoising summary:")
                for method, (_, _, m_info) in results.items():
                    print(f"    - {method}: removed {m_info['num_noise_alerts']} alerts")
            
            print(f"  Denoising result: {info['num_noise_alerts']} noise alerts removed, "
                  f"{len(alerts)} alerts remaining")
        
        # Continue with existing grouping code...
        deltas.sort()
        delta_dict = {}
        # ... rest of existing code ...
"""


# ============================================================================
# METHODS EXPLAINED
# ============================================================================

"""
NON-OVERLAP (Recommended for efficiency):
- Window size: 60s
- Stride: 60s (no overlap)
- Windows: [0-60], [60-120], [120-180], ...
- Use when: You want fastest execution, clear time-based separation

50% OVERLAP:
- Window size: 60s
- Stride: 30s (50% overlap)
- Windows: [0-60], [30-90], [60-120], ...
- Use when: You want to catch edge cases at window boundaries

75% OVERLAP:
- Window size: 60s
- Stride: 15s (75% overlap)
- Windows: [0-60], [15-75], [30-90], ...
- Use when: You want maximum sensitivity (slower, more thorough)
"""


# ============================================================================
# ALGORITHM EXPLAINED
# ============================================================================

"""
1. DIVIDE into sliding windows:
   - Split alerts by time into windows of size delta
   - Different stride sizes create non-overlap, 50%, or 75% overlapping

2. FLATTEN each alert:
   - Convert each alert JSON to set of (key, value) tuples
   - Recursively flattens nested dicts and lists

3. COMPUTE Jaccard similarity:
   - Jaccard(window_i, window_j) = |intersection| / |union|
   - Core logic: if 2 windows have high similarity (>= threshold),
     they represent the same periodic pattern = noise

4. MARK as noise:
   - All alerts in similar windows are marked as noise
   - Removed from dataset before grouping stage

5. BENEFIT:
   - Periodic garbage/spam patterns detected automatically
   - No need for manual threshold tuning
   - Works across different time periods
"""
