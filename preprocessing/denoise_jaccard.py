"""
Periodic Noise Detection using Jaccard Similarity on Sliding Windows

This module detects and filters periodic noise in alerts by:
1. Dividing alerts into sliding windows
2. Computing Jaccard similarity between all windows
3. Identifying patterns that repeat (indicate noise)
"""

from collections import defaultdict, Counter
import time
import bisect
import math


def flatten_alert(alert):
    """
    Các cảnh báo bảo mật thường có cấu trúc phức tạp (nested JSON). Hàm này sử dụng đệ quy để "trải phẳng" cảnh báo thành một tập hợp (set) các bộ (key, value).

    Ví dụ: {"network": {"ip": "1.1.1.1"}} trở thành ("network.ip", "1.1.1.1"). Việc trải phẳng giúp so sánh toàn diện mọi thuộc tính của cảnh báo
    """
    items = set()
    # print(f"        [DEBUG-flatten_alert] Alert={alert}")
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
    # print(f"        [DEBUG-flatten_alert] Alert ID={id(alert)}, Total flattened items={len(items)}")
    # print(f"        [DEBUG-flatten_alert] First 10 items: {sorted(list(items))[:10]}")
    # print(f"        [DEBUG-flatten_alert] All items: {sorted(list(items))}")
    return items


def jaccard_similarity(set1, set2):
    """
    Calculate Jaccard similarity between two sets.
    Jaccard(A, B) = |A ∩ B| / |A ∪ B|
    """
    if len(set1) == 0 and len(set2) == 0:
        result = 1.0
        print(f"        [DEBUG-jaccard_similarity] Both sets empty, returning 1.0")
        return result
    if len(set1) == 0 or len(set2) == 0:
        result = 0.0
        print(f"        [DEBUG-jaccard_similarity] One set empty: |set1|={len(set1)}, |set2|={len(set2)}, returning 0.0")
        return result
    
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    result = intersection / union if union > 0 else 0.0
    print(f"        [DEBUG-jaccard_similarity] |set1|={len(set1)}, |set2|={len(set2)}, |intersection|={intersection}, |union|={union}, similarity={result:.4f}")
    return result


def compute_field_variance(alerts):
    """
    Analyze variance/entropy of each field across all alerts.
    High variance fields (like dst_port) get low weights, stable fields get high weights.
    
    Returns: Dict[field_name → {'variance': 0-1, 'unique_count': N, 'entropy': float}]
    """
    if not alerts:
        return {}
    
    print(f"      [DEBUG-compute_field_variance] Starting variance analysis on {len(alerts)} alerts...")
    
    field_values = {}
    
    # Step 1: Collect all values per field
    for alert_idx, alert in enumerate(alerts):
        flattened = flatten_alert(alert)
        for key, value in flattened:
            if key not in field_values:
                field_values[key] = []
            field_values[key].append(value)
    
    # Step 2: Calculate entropy for each field
    field_variance = {}
    for field, values in field_values.items():
        counter = Counter(values)
        total = len(values)
        unique_count = len(counter)
        
        # Calculate Shannon entropy: -Σ(p × log2(p))
        entropy = 0.0
        for count in counter.values():
            p = count / total
            if p > 0:
                entropy -= p * math.log2(p)
        
        # Normalize by max possible entropy
        max_entropy = math.log2(unique_count) if unique_count > 1 else 1.0
        normalized_variance = entropy / max_entropy if max_entropy > 0 else 0.0
        
        field_variance[field] = {
            'variance': normalized_variance,
            'unique_count': unique_count,
            'entropy': entropy
        }
    
    # Sort and print top stable/variable fields
    sorted_by_variance = sorted(field_variance.items(), key=lambda x: x[1]['variance'])
    print(f"      [DEBUG-compute_field_variance] Top 5 STABLE fields (variance < 0.3):")
    for field, stats in sorted_by_variance[:5]:
        if stats['variance'] < 0.3:
            print(f"        {field}: variance={stats['variance']:.4f}, unique={stats['unique_count']}/{len(alerts)}")
    
    print(f"      [DEBUG-compute_field_variance] Top 5 VARIABLE fields (variance > 0.7):")
    for field, stats in sorted_by_variance[-5:]:
        if stats['variance'] > 0.7:
            print(f"        {field}: variance={stats['variance']:.4f}, unique={stats['unique_count']}/{len(alerts)}")
    
    return field_variance


def score_field_importance(field_variance):
    """
    Convert field variance to importance weights.
    weight = 1.0 - variance (inverse relationship)
    Then normalize so all weights sum to 1.0
    
    Returns: Dict[field_name → normalized_weight]
    """
    print(f"      [DEBUG-score_field_importance] Converting {len(field_variance)} fields to weights...")
    
    field_weights = {}
    
    # Weight = 1.0 - variance (inverse)
    for field, stats in field_variance.items():
        raw_weight = 1.0 - stats['variance']
        field_weights[field] = raw_weight
    
    # Normalize so weights sum to 1.0
    total_weight = sum(field_weights.values())
    if total_weight > 0:
        for field in field_weights:
            field_weights[field] /= total_weight
            # Apply minimum threshold (don't completely ignore any field)
            field_weights[field] = max(field_weights[field], 0.001)
    
    # Re-normalize after applying minimum
    total_weight = sum(field_weights.values())
    if total_weight > 0:
        for field in field_weights:
            field_weights[field] /= total_weight
    
    # Print top weighted fields
    sorted_by_weight = sorted(field_weights.items(), key=lambda x: x[1], reverse=True)
    print(f"      [DEBUG-score_field_importance] Top 10 most important fields:")
    for field, weight in sorted_by_weight[:10]:
        bar = '█' * int(weight * 50)
        print(f"        {field:<30s} weight={weight:.4f} {bar}")
    
    return field_weights


def attribute_scored_similarity(set1, set2, field_weights):
    """
    Calculate weighted Jaccard similarity using field importance weights.
    
    Uses PROPER weighted Jaccard on (key, value) PAIRS, not just fields:
    - Intersection: sum of weights for matching (key, value) pairs
    - Union: sum of weights for all unique (key, value) pairs
    
    Args:
        set1, set2: Flattened alert attribute sets [(key, value), ...]
        field_weights: Dict[field_name → weight]
    
    Returns: Similarity score in [0, 1]
    """
    if len(set1) == 0 and len(set2) == 0:
        return 1.0
    if len(set1) == 0 or len(set2) == 0:
        return 0.0
    
    # Proper weighted Jaccard on (key, value) pairs.
    # Treat each distinct (key, value) pair as an element with weight = field_weights[key]
    weighted_intersection = 0.0
    weighted_union = 0.0

    set1_pairs = set(set1)
    set2_pairs = set(set2)
    all_pairs = set1_pairs | set2_pairs

    for key, val in all_pairs:
        weight = field_weights.get(key, 0.0)
        in1 = (key, val) in set1_pairs
        in2 = (key, val) in set2_pairs
        if in1 and in2:
            weighted_intersection += weight
            weighted_union += weight
        elif in1 or in2:
            weighted_union += weight

    result = weighted_intersection / weighted_union if weighted_union > 0 else 0.0
    return result


def detect_periodic_noise_scored(windows, field_weights, similarity_threshold=0.70):
    """
    Find windows with periodic patterns using WEIGHTED attribute similarity.
    
    Args:
        windows: List of alert windows
        field_weights: Dict[field_name → importance_weight]
        similarity_threshold: Threshold for marking as noise
    
    Returns: Set of noise alert IDs
    """
    noise_indices = set()
    
    if len(windows) < 2:
        print(f"      [DEBUG-detect_periodic_noise_scored] Only {len(windows)} windows, skipping noise detection")
        return noise_indices
    
    print(f"      [DEBUG-detect_periodic_noise_scored] Starting detection on {len(windows)} windows (attribute scored), threshold={similarity_threshold:.2f}")
    
    # Convert each alert in window to flattened representation
    window_sets = []
    for idx, window in enumerate(windows):
        window_set = set()
        for alert in window:
            flattened = flatten_alert(alert)
            window_set.update(flattened)
        window_sets.append(window_set)
        if idx == 0:
            print(f"      [DEBUG-detect_periodic_noise_scored] Window 0: contains {len(window)} alerts, flattened set size={len(window_set)}")
    
    # Compare all pairs of windows
    pair_count = 0
    noise_pair_count = 0
    for i in range(len(windows)):
        for j in range(i + 1, len(windows)):
            similarity = attribute_scored_similarity(window_sets[i], window_sets[j], field_weights)
            pair_count += 1
            
            if pair_count <= 5:
                print(f"      [DEBUG-detect_periodic_noise_scored] Pair (W{i}, W{j}): similarity={similarity:.4f}, is_noise={similarity >= similarity_threshold}")
            
            if similarity >= similarity_threshold:
                noise_pair_count += 1
                # Mark all alerts in both windows as noise
                for alert in windows[i]:
                    noise_indices.add(id(alert))
                for alert in windows[j]:
                    noise_indices.add(id(alert))
    
    print(f"      [DEBUG-detect_periodic_noise_scored] Compared {pair_count} pairs, found {noise_pair_count} noise pairs")
    print(f"      [DEBUG-detect_periodic_noise_scored] Total unique noise alert IDs: {len(noise_indices)}")
    return noise_indices


def create_windows_non_overlap(alerts, timestamps, window_size):
    t_start = time.time()
    if len(alerts) == 0:
        return []

    print(f"      [DEBUG-create_windows_non_overlap] Starting OPTIMIZED create_windows for {len(alerts)} alerts, window_size={window_size}")
    
    # 1. Sắp xếp indices theo thời gian (O(N log N))
    sorted_indices = sorted(range(len(timestamps)), key=lambda i: timestamps[i])
    sorted_timestamps = sorted(timestamps)
    print(f"      [DEBUG-create_windows_non_overlap] Min timestamp: {sorted_timestamps[0]}, Max timestamp: {sorted_timestamps[-1]}")
    
    windows = []
    n = len(sorted_indices)
    i = 0 # Con trỏ chạy qua danh sách alert

    # 2. Duyệt tuyến tính (O(N)) - Nhảy qua các khoảng trống thời gian
    window_idx = 0
    while i < n:
        # Cửa sổ bắt đầu tại thời điểm của Alert hiện tại (Bỏ qua khoảng trống)
        current_window_start = timestamps[sorted_indices[i]]
        current_window_end = current_window_start + window_size
        
        window_alerts = []
        window_start_idx = i
        
        # Gom tất cả các alert nằm trong cửa sổ này
        # i chỉ tăng lên, không bao giờ quay lại
        while i < n and timestamps[sorted_indices[i]] < current_window_end:
            window_alerts.append(alerts[sorted_indices[i]])
            i += 1
        
        if window_alerts:
            windows.append(window_alerts)
            if window_idx == 0:
                print(f"      [DEBUG-create_windows_non_overlap] Window 0: start={current_window_start:.2f}, end={current_window_end:.2f}, alerts={len(window_alerts)}")
            window_idx += 1

    print(f"      [DEBUG-create_windows_non_overlap] - Optimized Loop finished. Created {len(windows)} active windows.")
    print(f"      [DEBUG-create_windows_non_overlap] Finished in {time.time() - t_start:.4f}s")
    
    return windows

def create_windows_50overlap(alerts, timestamps, window_size):
    """
    Create 50% overlapping windows (stride = window_size/2).
    Window i: [i*stride, i*stride + window_size) where stride = window_size/2
    
    OPTIMIZED: Uses binary search O(W log N) instead of nested loop O(W * N)
    """
    if len(alerts) == 0:
        return []
    
    print(f"      [DEBUG-create_windows_50overlap] Creating 50% overlapping windows for {len(alerts)} alerts, window_size={window_size}, stride={window_size/2:.2f}")
    
    windows = []
    sorted_indices = sorted(range(len(timestamps)), key=lambda i: timestamps[i])
    sorted_timestamps = [timestamps[i] for i in sorted_indices]
    
    print(f"      [DEBUG-create_windows_50overlap] Time range: [{sorted_timestamps[0]:.2f}, {sorted_timestamps[-1]:.2f}]")
    
    min_ts = sorted_timestamps[0]
    max_ts = sorted_timestamps[-1]
    
    stride = window_size / 2.0
    window_start = min_ts
    window_idx = 0
    
    while window_start <= max_ts:
        window_end = window_start + window_size
        
        # Use binary search to find range [start_idx, end_idx) of alerts in this window
        start_idx = bisect.bisect_left(sorted_timestamps, window_start)
        end_idx = bisect.bisect_left(sorted_timestamps, window_end)
        
        if start_idx < end_idx:
            window_alerts = [alerts[sorted_indices[i]] for i in range(start_idx, end_idx)]
            windows.append(window_alerts)
            if window_idx == 0:
                print(f"      [DEBUG-create_windows_50overlap] Window 0: [{window_start:.2f}, {window_end:.2f}), alerts={len(window_alerts)}")
            window_idx += 1
        
        window_start += stride
    
    print(f"      [DEBUG-create_windows_50overlap] Total windows created: {len(windows)}")
    return windows


def create_windows_75overlap(alerts, timestamps, window_size):
    """
    Create 75% overlapping windows (stride = window_size/4).
    Window i: [i*stride, i*stride + window_size) where stride = window_size/4
    
    OPTIMIZED: Uses binary search O(W log N) instead of nested loop O(W * N)
    """
    if len(alerts) == 0:
        return []
    
    print(f"      [DEBUG-create_windows_75overlap] Creating 75% overlapping windows for {len(alerts)} alerts, window_size={window_size}, stride={window_size/4:.2f}")
    
    windows = []
    sorted_indices = sorted(range(len(timestamps)), key=lambda i: timestamps[i])
    sorted_timestamps = [timestamps[i] for i in sorted_indices]
    
    print(f"      [DEBUG-create_windows_75overlap] Time range: [{sorted_timestamps[0]:.2f}, {sorted_timestamps[-1]:.2f}]")
    
    min_ts = sorted_timestamps[0]
    max_ts = sorted_timestamps[-1]
    
    stride = window_size / 4.0
    window_start = min_ts
    window_idx = 0
    
    while window_start <= max_ts:
        window_end = window_start + window_size
        
        # Use binary search to find range [start_idx, end_idx) of alerts in this window
        start_idx = bisect.bisect_left(sorted_timestamps, window_start)
        end_idx = bisect.bisect_left(sorted_timestamps, window_end)
        
        if start_idx < end_idx:
            window_alerts = [alerts[sorted_indices[i]] for i in range(start_idx, end_idx)]
            windows.append(window_alerts)
            if window_idx == 0:
                print(f"      [DEBUG-create_windows_75overlap] Window 0: [{window_start:.2f}, {window_end:.2f}), alerts={len(window_alerts)}")
            window_idx += 1
        
        window_start += stride
    
    print(f"      [DEBUG-create_windows_75overlap] Total windows created: {len(windows)}")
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
        print(f"      [DEBUG-detect_periodic_noise] Only {len(windows)} windows, skipping noise detection")
        return noise_indices
    
    print(f"      [DEBUG-detect_periodic_noise] Starting detection on {len(windows)} windows, threshold={jaccard_threshold}")
    
    # Convert each alert in window to flattened representation
    window_sets = []
    for idx, window in enumerate(windows):
        window_set = set()
        for alert in window:
            flattened = flatten_alert(alert)
            window_set.update(flattened)
        window_sets.append(window_set)
        if idx == 0:
            print(f"      [DEBUG-detect_periodic_noise] Window 0: contains {len(window)} alerts, flattened set size={len(window_set)}")
    
    # Compare all pairs of windows
    pair_count = 0
    noise_pair_count = 0
    for i in range(len(windows)):
        for j in range(i + 1, len(windows)):
            similarity = jaccard_similarity(window_sets[i], window_sets[j])
            pair_count += 1
            
            if pair_count <= 5:
                print(f"      [DEBUG-detect_periodic_noise] Pair (W{i}, W{j}): similarity={similarity:.4f}, is_noise={similarity >= jaccard_threshold}")
            
            if similarity >= jaccard_threshold:
                noise_pair_count += 1
                # Mark all alerts in both windows as noise
                for alert in windows[i]:
                    # Store alert object reference to identify later
                    noise_indices.add(id(alert))
                for alert in windows[j]:
                    noise_indices.add(id(alert))
    
    print(f"      [DEBUG-detect_periodic_noise] Compared {pair_count} pairs, found {noise_pair_count} noise pairs")
    print(f"      [DEBUG-detect_periodic_noise] Total unique noise alert IDs: {len(noise_indices)}")
    return noise_indices


def denoise_alerts_non_overlap(alerts, timestamps, delta, jaccard_threshold=0.8, use_attribute_scorer=False):
    """
    Remove periodic noise using non-overlapping windows.
    
    Args:
        alerts: list of Alert objects
        timestamps: list of timestamps
        delta: window size (in seconds)
        jaccard_threshold: Jaccard similarity threshold (default 0.8)
        use_attribute_scorer: If True, use adaptive attribute scorer instead of Jaccard
    
    Returns:
        tuple: (filtered_alerts, filtered_timestamps, noise_info)
    """
    t_start = time.time()
    scorer_label = "ATTRIBUTE SCORER" if use_attribute_scorer else "JACCARD"
    print(f"\n   [DEBUG-denoise_alerts_non_overlap] ===== STARTING NON-OVERLAP DENOISING ({scorer_label}) =====")
    print(f"   [DEBUG-denoise_alerts_non_overlap] Total alerts: {len(alerts)}")
    print(f"   [DEBUG-denoise_alerts_non_overlap] Window size (delta): {delta}s")
    print(f"   [DEBUG-denoise_alerts_non_overlap] Scorer: {'Attribute Scorer' if use_attribute_scorer else f'Jaccard (threshold={jaccard_threshold})'}")
    if len(alerts) > 0:
        print(f"   [DEBUG-denoise_alerts_non_overlap] First alert ID: {id(alerts[0])}, timestamp: {timestamps[0]:.2f}")
    
    # 1. Tạo cửa sổ
    t_win = time.time()
    windows = create_windows_non_overlap(alerts, timestamps, delta)
    print(f"   [DEBUG-denoise_alerts_non_overlap] - Window creation: {len(windows)} windows (Time: {time.time() - t_win:.4f}s)")

    # 2. Phát hiện nhiễu
    t_detect = time.time()
    if use_attribute_scorer:
        # Compute field variance and importance
        field_variance = compute_field_variance(alerts)
        field_weights = score_field_importance(field_variance)
        # Use the passed jaccard_threshold so weighted scorer uses same decision boundary
        adaptive_threshold = jaccard_threshold
        noise_indices = detect_periodic_noise_scored(windows, field_weights, adaptive_threshold)
    else:
        noise_indices = detect_periodic_noise(windows, jaccard_threshold)
    print(f"   [DEBUG-denoise_alerts_non_overlap] - Noise detection finished (Time: {time.time() - t_detect:.4f}s)")
    
    # 3. Lọc dữ liệu
    t_filter = time.time()
    filtered_alerts = []
    filtered_timestamps = []
    for idx, (alert, ts) in enumerate(zip(alerts, timestamps)):
        is_noise = id(alert) in noise_indices
        if idx == 0:
            print(f"   [DEBUG-denoise_alerts_non_overlap] First alert (idx=0): is_noise={is_noise}")
        if not is_noise:
            filtered_alerts.append(alert)
            filtered_timestamps.append(ts)
    
    noise_info = {
        'method': f'non-overlap-{scorer_label}',
        'window_size': delta,
        'num_windows': len(windows),
        'num_noise_alerts': len(alerts) - len(filtered_alerts),
        'threshold': jaccard_threshold if not use_attribute_scorer else 0.50,
        'use_attribute_scorer': use_attribute_scorer
    }
    # Provide indices of alerts marked as noise for callers that want to flag instead of remove
    noise_info['noise_indices'] = noise_indices
    
    print(f"   [DEBUG-denoise_alerts_non_overlap] - Filtering completed:")
    print(f"       Original alerts: {len(alerts)}")
    print(f"       Noise alerts: {noise_info['num_noise_alerts']}")
    print(f"       Filtered alerts: {len(filtered_alerts)}")
    print(f"       Noise rate: {100 * noise_info['num_noise_alerts'] / len(alerts):.2f}%")
    print(f"   [DEBUG-denoise_alerts_non_overlap] End non-overlap (Total Time: {time.time() - t_start:.4f}s)")
    print(f"   [DEBUG-denoise_alerts_non_overlap] ===== DENOISING COMPLETE =====")
    return filtered_alerts, filtered_timestamps, noise_info


def denoise_alerts_50overlap(alerts, timestamps, delta, jaccard_threshold=0.8, use_attribute_scorer=False):
    """
    Remove periodic noise using 50% overlapping windows.
    
    Args:
        alerts: list of Alert objects
        timestamps: list of timestamps
        delta: window size (in seconds)
        jaccard_threshold: Jaccard similarity threshold (default 0.8)
        use_attribute_scorer: If True, use adaptive attribute scorer instead of Jaccard
    """
    t_start = time.time()
    scorer_label = "ATTRIBUTE SCORER" if use_attribute_scorer else "JACCARD"
    print(f"\n   [DEBUG-denoise_alerts_50overlap] ===== STARTING 50% OVERLAP DENOISING ({scorer_label}) =====")
    print(f"   [DEBUG-denoise_alerts_50overlap] Total alerts: {len(alerts)}")
    print(f"   [DEBUG-denoise_alerts_50overlap] Window size (delta): {delta}s (stride: {delta/2:.2f}s)")
    print(f"   [DEBUG-denoise_alerts_50overlap] Scorer: {'Attribute Scorer' if use_attribute_scorer else f'Jaccard (threshold={jaccard_threshold})'}")
    
    windows = create_windows_50overlap(alerts, timestamps, delta)
    print(f"   [DEBUG-denoise_alerts_50overlap] Created {len(windows)} overlapping windows")
    
    if use_attribute_scorer:
        field_variance = compute_field_variance(alerts)
        field_weights = score_field_importance(field_variance)
        adaptive_threshold = jaccard_threshold  # Use the passed threshold for parity with Jaccard
        noise_indices = detect_periodic_noise_scored(windows, field_weights, adaptive_threshold)
    else:
        noise_indices = detect_periodic_noise(windows, jaccard_threshold)
    
    filtered_alerts = []
    filtered_timestamps = []
    for idx, (alert, ts) in enumerate(zip(alerts, timestamps)):
        is_noise = id(alert) in noise_indices
        if idx == 0:
            print(f"   [DEBUG-denoise_alerts_50overlap] First alert (idx=0): is_noise={is_noise}")
        if not is_noise:
            filtered_alerts.append(alert)
            filtered_timestamps.append(ts)
    
    noise_info = {
        'method': f'50% overlap-{scorer_label}',
        'window_size': delta,
        'num_windows': len(windows),
        'num_noise_alerts': len(alerts) - len(filtered_alerts),
        'threshold': jaccard_threshold if not use_attribute_scorer else 0.70,
        'use_attribute_scorer': use_attribute_scorer
    }
    noise_info['noise_indices'] = noise_indices
    
    print(f"   [DEBUG-denoise_alerts_50overlap] Filtered: {len(alerts)} -> {len(filtered_alerts)} alerts")
    print(f"   [DEBUG-denoise_alerts_50overlap] ===== DENOISING COMPLETE =====")
    return filtered_alerts, filtered_timestamps, noise_info


def denoise_alerts_75overlap(alerts, timestamps, delta, jaccard_threshold=0.8, use_attribute_scorer=False):
    """
    Remove periodic noise using 75% overlapping windows.
    
    Args:
        alerts: list of Alert objects
        timestamps: list of timestamps
        delta: window size (in seconds)
        jaccard_threshold: Jaccard similarity threshold (default 0.8)
        use_attribute_scorer: If True, use adaptive attribute scorer instead of Jaccard
    """
    t_start = time.time()
    scorer_label = "ATTRIBUTE SCORER" if use_attribute_scorer else "JACCARD"
    print(f"\n   [DEBUG-denoise_alerts_75overlap] ===== STARTING 75% OVERLAP DENOISING ({scorer_label}) =====")
    print(f"   [DEBUG-denoise_alerts_75overlap] Total alerts: {len(alerts)}")
    print(f"   [DEBUG-denoise_alerts_75overlap] Window size (delta): {delta}s (stride: {delta/4:.2f}s)")
    print(f"   [DEBUG-denoise_alerts_75overlap] Scorer: {'Attribute Scorer' if use_attribute_scorer else f'Jaccard (threshold={jaccard_threshold})'}")
    
    windows = create_windows_75overlap(alerts, timestamps, delta)
    print(f"   [DEBUG-denoise_alerts_75overlap] Created {len(windows)} overlapping windows")
    
    if use_attribute_scorer:
        field_variance = compute_field_variance(alerts)
        field_weights = score_field_importance(field_variance)
        adaptive_threshold = jaccard_threshold  # Use the passed threshold for parity with Jaccard
        noise_indices = detect_periodic_noise_scored(windows, field_weights, adaptive_threshold)
    else:
        noise_indices = detect_periodic_noise(windows, jaccard_threshold)
    
    filtered_alerts = []
    filtered_timestamps = []
    for idx, (alert, ts) in enumerate(zip(alerts, timestamps)):
        is_noise = id(alert) in noise_indices
        if idx == 0:
            print(f"   [DEBUG-denoise_alerts_75overlap] First alert (idx=0): is_noise={is_noise}")
        if not is_noise:
            filtered_alerts.append(alert)
            filtered_timestamps.append(ts)
    
    noise_info = {
        'method': f'75% overlap-{scorer_label}',
        'window_size': delta,
        'num_windows': len(windows),
        'num_noise_alerts': len(alerts) - len(filtered_alerts),
        'threshold': jaccard_threshold if not use_attribute_scorer else 0.70,
        'use_attribute_scorer': use_attribute_scorer
    }
    noise_info['noise_indices'] = noise_indices
    
    print(f"   [DEBUG-denoise_alerts_75overlap] Filtered: {len(alerts)} -> {len(filtered_alerts)} alerts")
    print(f"   [DEBUG-denoise_alerts_75overlap] ===== DENOISING COMPLETE =====")
    return filtered_alerts, filtered_timestamps, noise_info


def denoise_alerts_all_methods(alerts, timestamps, delta, jaccard_threshold=0.8, use_attribute_scorer=False):
    """
    Apply all 3 denoising methods and return all results.
    Useful for comparison and evaluation.
    
    Args:
        alerts: list of Alert objects
        timestamps: list of timestamps
        delta: window size (in seconds)
        jaccard_threshold: Jaccard similarity threshold (default 0.8)
        use_attribute_scorer: If True, use adaptive attribute scorer instead of Jaccard
    
    Returns:
        dict with keys: 'non_overlap', '50overlap', '75overlap'
        Each value is a tuple: (filtered_alerts, filtered_timestamps, noise_info)
    """
    results = {
        'non_overlap': denoise_alerts_non_overlap(alerts, timestamps, delta, jaccard_threshold, use_attribute_scorer),
        '50overlap': denoise_alerts_50overlap(alerts, timestamps, delta, jaccard_threshold, use_attribute_scorer),
        '75overlap': denoise_alerts_75overlap(alerts, timestamps, delta, jaccard_threshold, use_attribute_scorer)
    }
    return results
