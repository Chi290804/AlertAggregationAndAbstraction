"""
Periodic Noise Detection using Jaccard Similarity on Sliding Windows

This module detects and filters periodic noise in alerts by:
1. Dividing alerts into sliding windows
2. Computing Jaccard similarity between all windows
3. Identifying patterns that repeat (indicate noise)
"""

from collections import defaultdict


def flatten_alert(alert):
    """
    Convert alert dictionary to a flattened set of (key, value) tuples.
    Recursively flattens nested dictionaries.
    """
    items = set()
    
    def flatten_dict(d, prefix=''):
        for key, value in d.items():
            full_key = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                flatten_dict(value, full_key)
            elif isinstance(value, list):
                for v in value:
                    if isinstance(v, dict):
                        flatten_dict(v, full_key)
                    else:
                        items.add((full_key, str(v)))
            else:
                items.add((full_key, str(value)))
    
    flatten_dict(alert.d)
    return items


def jaccard_similarity(set1, set2):
    """
    Calculate Jaccard similarity between two sets.
    Jaccard(A, B) = |A ∩ B| / |A ∪ B|
    """
    if len(set1) == 0 and len(set2) == 0:
        return 1.0
    if len(set1) == 0 or len(set2) == 0:
        return 0.0
    
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    return intersection / union if union > 0 else 0.0


def create_windows_non_overlap(alerts, timestamps, window_size):
    """
    Create non-overlapping windows (stride = window_size).
    Window i: [i*window_size, (i+1)*window_size)
    """
    if len(alerts) == 0:
        return []
    
    windows = []
    sorted_indices = sorted(range(len(timestamps)), key=lambda i: timestamps[i])
    
    min_ts = timestamps[sorted_indices[0]]
    max_ts = timestamps[sorted_indices[-1]]
    
    window_start = min_ts
    while window_start <= max_ts:
        window_end = window_start + window_size
        window_alerts = []
        for idx in sorted_indices:
            if window_start <= timestamps[idx] < window_end:
                window_alerts.append(alerts[idx])
        if window_alerts:
            windows.append(window_alerts)
        window_start = window_end
    
    return windows


def create_windows_50overlap(alerts, timestamps, window_size):
    """
    Create 50% overlapping windows (stride = window_size/2).
    Window i: [i*stride, i*stride + window_size) where stride = window_size/2
    """
    if len(alerts) == 0:
        return []
    
    windows = []
    sorted_indices = sorted(range(len(timestamps)), key=lambda i: timestamps[i])
    
    min_ts = timestamps[sorted_indices[0]]
    max_ts = timestamps[sorted_indices[-1]]
    
    stride = window_size / 2.0
    window_start = min_ts
    while window_start <= max_ts:
        window_end = window_start + window_size
        window_alerts = []
        for idx in sorted_indices:
            if window_start <= timestamps[idx] < window_end:
                window_alerts.append(alerts[idx])
        if window_alerts:
            windows.append(window_alerts)
        window_start += stride
    
    return windows


def create_windows_75overlap(alerts, timestamps, window_size):
    """
    Create 75% overlapping windows (stride = window_size/4).
    Window i: [i*stride, i*stride + window_size) where stride = window_size/4
    """
    if len(alerts) == 0:
        return []
    
    windows = []
    sorted_indices = sorted(range(len(timestamps)), key=lambda i: timestamps[i])
    
    min_ts = timestamps[sorted_indices[0]]
    max_ts = timestamps[sorted_indices[-1]]
    
    stride = window_size / 4.0
    window_start = min_ts
    while window_start <= max_ts:
        window_end = window_start + window_size
        window_alerts = []
        for idx in sorted_indices:
            if window_start <= timestamps[idx] < window_end:
                window_alerts.append(alerts[idx])
        if window_alerts:
            windows.append(window_alerts)
        window_start += stride
    
    return windows


def detect_periodic_noise(windows, jaccard_threshold=0.8):
    """
    Find windows with periodic patterns (noise).
    Returns a set of alert indices that are identified as noise.
    
    Compares all windows pairwise to find similar patterns.
    If Jaccard(window_i, window_j) >= threshold, both windows are marked as noise.
    """
    noise_indices = set()
    
    if len(windows) < 2:
        return noise_indices
    
    # Convert each alert in window to flattened representation
    window_sets = []
    for window in windows:
        window_set = set()
        for alert in window:
            window_set.update(flatten_alert(alert))
        window_sets.append(window_set)
    
    # Compare all pairs of windows
    for i in range(len(windows)):
        for j in range(i + 1, len(windows)):
            similarity = jaccard_similarity(window_sets[i], window_sets[j])
            
            if similarity >= jaccard_threshold:
                # Mark all alerts in both windows as noise
                for alert in windows[i]:
                    # Store alert object reference to identify later
                    noise_indices.add(id(alert))
                for alert in windows[j]:
                    noise_indices.add(id(alert))
    
    return noise_indices


def denoise_alerts_non_overlap(alerts, timestamps, delta, jaccard_threshold=0.8):
    """
    Remove periodic noise using non-overlapping windows.
    
    Args:
        alerts: list of Alert objects
        timestamps: list of timestamps
        delta: window size (in seconds)
        jaccard_threshold: Jaccard similarity threshold (default 0.8)
    
    Returns:
        tuple: (filtered_alerts, filtered_timestamps, noise_info)
    """
    windows = create_windows_non_overlap(alerts, timestamps, delta)
    noise_indices = detect_periodic_noise(windows, jaccard_threshold)
    
    filtered_alerts = []
    filtered_timestamps = []
    for alert, ts in zip(alerts, timestamps):
        if id(alert) not in noise_indices:
            filtered_alerts.append(alert)
            filtered_timestamps.append(ts)
    
    noise_info = {
        'method': 'non-overlap',
        'window_size': delta,
        'num_windows': len(windows),
        'num_noise_alerts': len(alerts) - len(filtered_alerts),
        'jaccard_threshold': jaccard_threshold
    }
    
    return filtered_alerts, filtered_timestamps, noise_info


def denoise_alerts_50overlap(alerts, timestamps, delta, jaccard_threshold=0.8):
    """
    Remove periodic noise using 50% overlapping windows.
    """
    windows = create_windows_50overlap(alerts, timestamps, delta)
    noise_indices = detect_periodic_noise(windows, jaccard_threshold)
    
    filtered_alerts = []
    filtered_timestamps = []
    for alert, ts in zip(alerts, timestamps):
        if id(alert) not in noise_indices:
            filtered_alerts.append(alert)
            filtered_timestamps.append(ts)
    
    noise_info = {
        'method': '50% overlap',
        'window_size': delta,
        'num_windows': len(windows),
        'num_noise_alerts': len(alerts) - len(filtered_alerts),
        'jaccard_threshold': jaccard_threshold
    }
    
    return filtered_alerts, filtered_timestamps, noise_info


def denoise_alerts_75overlap(alerts, timestamps, delta, jaccard_threshold=0.8):
    """
    Remove periodic noise using 75% overlapping windows.
    """
    windows = create_windows_75overlap(alerts, timestamps, delta)
    noise_indices = detect_periodic_noise(windows, jaccard_threshold)
    
    filtered_alerts = []
    filtered_timestamps = []
    for alert, ts in zip(alerts, timestamps):
        if id(alert) not in noise_indices:
            filtered_alerts.append(alert)
            filtered_timestamps.append(ts)
    
    noise_info = {
        'method': '75% overlap',
        'window_size': delta,
        'num_windows': len(windows),
        'num_noise_alerts': len(alerts) - len(filtered_alerts),
        'jaccard_threshold': jaccard_threshold
    }
    
    return filtered_alerts, filtered_timestamps, noise_info


def denoise_alerts_all_methods(alerts, timestamps, delta, jaccard_threshold=0.8):
    """
    Apply all 3 denoising methods and return all results.
    Useful for comparison and evaluation.
    
    Returns:
        dict with keys: 'non_overlap', '50overlap', '75overlap'
        Each value is a tuple: (filtered_alerts, filtered_timestamps, noise_info)
    """
    results = {
        'non_overlap': denoise_alerts_non_overlap(alerts, timestamps, delta, jaccard_threshold),
        '50overlap': denoise_alerts_50overlap(alerts, timestamps, delta, jaccard_threshold),
        '75overlap': denoise_alerts_75overlap(alerts, timestamps, delta, jaccard_threshold)
    }
    return results
