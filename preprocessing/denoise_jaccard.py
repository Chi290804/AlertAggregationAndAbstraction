"""
Periodic Noise Detection using Jaccard Similarity on Sliding Windows

This module detects and filters periodic noise in alerts by:
1. Dividing alerts into sliding windows
2. Computing Jaccard similarity between all windows
3. Identifying patterns that repeat (indicate noise)
"""

from collections import defaultdict
import time
import bisect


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
        # print(f"        [DEBUG-jaccard_similarity] Both sets empty, returning 1.0")
        return result
    if len(set1) == 0 or len(set2) == 0:
        result = 0.0
        # print(f"        [DEBUG-jaccard_similarity] One set empty: |set1|={len(set1)}, |set2|={len(set2)}, returning 0.0")
        return result
    
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    result = intersection / union if union > 0 else 0.0
    # print(f"        [DEBUG-jaccard_similarity] |set1|={len(set1)}, |set2|={len(set2)}, |intersection|={intersection}, |union|={union}, similarity={result:.4f}")
    return result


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


def split_groups_by_cohesion(groups, threshold_min=0.3, split_threshold=None, min_subgroup_size=2):
    """
    For each Group in `groups`, compute the average pairwise Jaccard similarity
    between all alerts in the group (Cohesion). If Cohesion < threshold_min,
    split the group into connected components where edges exist for pairs with
    similarity >= split_threshold. Components with size < min_subgroup_size are
    marked as noise (alerts removed).

    Returns: (new_groups, noise_alerts)
      - new_groups: list of Group objects (possibly same as input for cohesive groups)
      - noise_alerts: list of Alert objects that were marked as noise (removed)
    """
    if split_threshold is None:
        split_threshold = threshold_min

    # Lazy import to avoid circular import problems at module-import time
    try:
        from clustering.objects import Group
    except Exception:
        Group = None

    print(f"      [COHESION-START] split_groups_by_cohesion: groups={len(groups)}, threshold_min={threshold_min}, split_threshold={split_threshold}, min_subgroup_size={min_subgroup_size}")

    new_groups = []
    noise_alerts = []

    for group in groups:
        t_group_start = time.time()
        n = len(group.alerts)
        gid = getattr(group, 'id', 'N/A')
        print(f"      [COHESION] Processing Group {gid}: size={n}")

        if n < 2:
            print(f"      [COHESION] Group {gid}: too small (n<{2}), keeping as-is")
            new_groups.append(group)
            continue

        if n > 200:
            print(f"      [COHESION] Group {gid}: large group (n={n}), O(n^2) pairwise compute may be slow")

        # Precompute flattened sets for each alert
        t_flat_start = time.time()
        sets = [flatten_alert(alert) for alert in group.alerts]
        t_flat = time.time() - t_flat_start

        # Pairwise similarities
        sims = [[0.0] * n for _ in range(n)]
        sum_sim = 0.0
        pair_cnt = 0
        t_sims_start = time.time()
        for i in range(n):
            for j in range(i + 1, n):
                s = jaccard_similarity(sets[i], sets[j])
                sims[i][j] = s
                sims[j][i] = s
                sum_sim += s
                pair_cnt += 1
        t_sims = time.time() - t_sims_start

        cohesion = (sum_sim / pair_cnt) if pair_cnt > 0 else 1.0
        print(f"      [COHESION] Group {gid}: cohesion={cohesion:.4f} (flatten={t_flat:.3f}s, pairs={t_sims:.3f}s)")

        if cohesion >= threshold_min:
            # Group is cohesive enough; keep as-is
            print(f"      [COHESION] Group {gid}: cohesive (>= {threshold_min}), kept")
            new_groups.append(group)
            continue

        # Split group into components based on split_threshold
        adj = {i: set() for i in range(n)}
        for i in range(n):
            for j in range(i + 1, n):
                if sims[i][j] >= split_threshold:
                    adj[i].add(j)
                    adj[j].add(i)

        visited = set()
        components = []
        for i in range(n):
            if i in visited:
                continue
            stack = [i]
            comp = []
            while stack:
                u = stack.pop()
                if u in visited:
                    continue
                visited.add(u)
                comp.append(u)
                for v in adj[u]:
                    if v not in visited:
                        stack.append(v)
            components.append(comp)

        comp_sizes = [len(c) for c in components]
        comp_sizes_sorted = sorted(comp_sizes, reverse=True)
        print(f"      [COHESION] Group {gid}: components={len(components)}, component_sizes_top={comp_sizes_sorted[:10]}")

        # Build new groups from components (size >= min_subgroup_size) and mark small ones as noise
        removed_count = 0
        for comp in components:
            if len(comp) >= min_subgroup_size:
                g = Group()
                alerts_to_add = [group.alerts[idx] for idx in comp]
                g.add_to_group(alerts_to_add)
                new_groups.append(g)
            else:
                # mark as noise
                for idx in comp:
                    alert = group.alerts[idx]
                    alert.noise = True
                    noise_alerts.append(alert)
                    removed_count += 1

        sample_reps = []
        for comp in components[:5]:
            if len(comp) > 0:
                sample_reps.append(id(group.alerts[comp[0]]))

        print(f"      [COHESION] Group {gid}: cohesion={cohesion:.3f}, components={len(components)}, removed_noise={removed_count}, sample_reps={sample_reps}, time={(time.time() - t_group_start):.3f}s")

    return new_groups, noise_alerts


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
    t_start = time.time()
    print(f"\n   [DEBUG-denoise_alerts_non_overlap] ===== STARTING NON-OVERLAP DENOISING =====")
    print(f"   [DEBUG-denoise_alerts_non_overlap] Total alerts: {len(alerts)}")
    print(f"   [DEBUG-denoise_alerts_non_overlap] Window size (delta): {delta}s")
    print(f"   [DEBUG-denoise_alerts_non_overlap] Jaccard threshold: {jaccard_threshold}")
    if len(alerts) > 0:
        print(f"   [DEBUG-denoise_alerts_non_overlap] First alert ID: {id(alerts[0])}, timestamp: {timestamps[0]:.2f}")
    
    # 1. Tạo cửa sổ
    t_win = time.time()
    windows = create_windows_non_overlap(alerts, timestamps, delta)
    print(f"   [DEBUG-denoise_alerts_non_overlap] - Window creation: {len(windows)} windows (Time: {time.time() - t_win:.4f}s)")

    # 2. Phát hiện nhiễu (Điểm nghẽn tiềm năng)
    t_detect = time.time()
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
        'method': 'non-overlap',
        'window_size': delta,
        'num_windows': len(windows),
        'num_noise_alerts': len(alerts) - len(filtered_alerts),
        'jaccard_threshold': jaccard_threshold
    }
    
    print(f"   [DEBUG-denoise_alerts_non_overlap] - Filtering completed:")
    print(f"       Original alerts: {len(alerts)}")
    print(f"       Noise alerts: {noise_info['num_noise_alerts']}")
    print(f"       Filtered alerts: {len(filtered_alerts)}")
    print(f"       Noise rate: {100 * noise_info['num_noise_alerts'] / len(alerts):.2f}%")
    print(f"   [DEBUG-denoise_alerts_non_overlap] End non-overlap (Total Time: {time.time() - t_start:.4f}s)")
    print(f"   [DEBUG-denoise_alerts_non_overlap] ===== DENOISING COMPLETE =====")
    return filtered_alerts, filtered_timestamps, noise_info


def denoise_alerts_50overlap(alerts, timestamps, delta, jaccard_threshold=0.8):
    """
    Remove periodic noise using 50% overlapping windows.
    """
    t_start = time.time()
    print(f"\n   [DEBUG-denoise_alerts_50overlap] ===== STARTING 50% OVERLAP DENOISING =====")
    print(f"   [DEBUG-denoise_alerts_50overlap] Total alerts: {len(alerts)}")
    print(f"   [DEBUG-denoise_alerts_50overlap] Window size (delta): {delta}s (stride: {delta/2:.2f}s)")
    
    windows = create_windows_50overlap(alerts, timestamps, delta)
    print(f"   [DEBUG-denoise_alerts_50overlap] Created {len(windows)} overlapping windows")
    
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
        'method': '50% overlap',
        'window_size': delta,
        'num_windows': len(windows),
        'num_noise_alerts': len(alerts) - len(filtered_alerts),
        'jaccard_threshold': jaccard_threshold
    }
    
    print(f"   [DEBUG-denoise_alerts_50overlap] Filtered: {len(alerts)} -> {len(filtered_alerts)} alerts")
    print(f"   [DEBUG-denoise_alerts_50overlap] ===== DENOISING COMPLETE =====")
    return filtered_alerts, filtered_timestamps, noise_info


def denoise_alerts_75overlap(alerts, timestamps, delta, jaccard_threshold=0.8):
    """
    Remove periodic noise using 75% overlapping windows.
    """
    t_start = time.time()
    print(f"\n   [DEBUG-denoise_alerts_75overlap] ===== STARTING 75% OVERLAP DENOISING =====")
    print(f"   [DEBUG-denoise_alerts_75overlap] Total alerts: {len(alerts)}")
    print(f"   [DEBUG-denoise_alerts_75overlap] Window size (delta): {delta}s (stride: {delta/4:.2f}s)")
    
    windows = create_windows_75overlap(alerts, timestamps, delta)
    print(f"   [DEBUG-denoise_alerts_75overlap] Created {len(windows)} overlapping windows")
    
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
        'method': '75% overlap',
        'window_size': delta,
        'num_windows': len(windows),
        'num_noise_alerts': len(alerts) - len(filtered_alerts),
        'jaccard_threshold': jaccard_threshold
    }
    
    print(f"   [DEBUG-denoise_alerts_75overlap] Filtered: {len(alerts)} -> {len(filtered_alerts)} alerts")
    print(f"   [DEBUG-denoise_alerts_75overlap] ===== DENOISING COMPLETE =====")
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
