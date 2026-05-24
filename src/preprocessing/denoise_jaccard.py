# denoise_jaccard.py
import re
import time
import random
import logging
from typing import Set, Tuple, List, Iterable

try:
    import networkx as nx
except Exception:
    nx = None

logger = logging.getLogger(__name__)

# Biểu thức kiểm tra giá trị dạng hex/ngẫu nhiên
HEX_RE = re.compile(r'^(0x)?[0-9a-fA-F\:]{8,}$')
# Các trường timestamp/time sẽ bị loại bỏ khỏi so sánh nội dung
EXCLUDE_KEY_SUBSTR = {"timestamp", "time"}


def _is_probable_hex(s: str) -> bool:
    """Kiểm tra xem một chuỗi có thể là giá trị hex ngẫu nhiên hay không.

    Tham số:
    - s: chuỗi đầu vào

    Trả về: True nếu có khả năng là hex/random-id, False otherwise.
    """
    if not isinstance(s, str):
        return False
    s_clean = re.sub(r"[^0-9a-fA-F]", "", s.strip())
    return len(s_clean) >= 8 and bool(re.fullmatch(r"[0-9a-fA-F]+", s_clean))


def _should_exclude_key(key: str) -> bool:
    """Kiểm tra xem key (đường dẫn trường) có nên bị loại bỏ khỏi so sánh.

    Loại bỏ các trường dạng thời gian/timestamp; các trường khác (vd. *_id) sẽ được
    giữ lại nhưng được giảm trọng số khi tính similarity.

    Tham số:
    - key: đường dẫn trường (ví dụ 'src.ip' hoặc 'user.id')

    Trả về: True nếu nên loại bỏ, False nếu nên giữ.
    """
    if not key:
        return False
    k = key.lower()
    for sub in EXCLUDE_KEY_SUBSTR:
        if sub in k:
            return True
    if k in ('ts',) or k.endswith('_ts') or k.endswith('.time'):
        return True
    return False


def _flatten_to_key_values(obj, parent_key: str = '') -> List[Tuple[str, str]]:
    """Chuyển một dict/lists lồng nhau thành danh sách cặp (key_path, value_str).

    Tham số:
    - obj: dict, list hoặc giá trị đơn
    - parent_key: tiền tố đường dẫn dùng cho các trường lồng nhau

    Trả về: danh sách (key_path, value) (value là chuỗi, đã lower-case).
    """
    pairs = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            key_path = f"{parent_key}.{k}" if parent_key else k
            if _should_exclude_key(key_path):
                continue
            if isinstance(v, (dict, list)):
                pairs.extend(_flatten_to_key_values(v, key_path))
            else:
                if v is None:
                    continue
                s = str(v).strip()
                if s == '' or _is_probable_hex(s):
                    continue
                pairs.append((key_path, s.lower()))
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            key_path = f"{parent_key}[{i}]" if parent_key else f"[{i}]"
            if isinstance(item, (dict, list)):
                pairs.extend(_flatten_to_key_values(item, key_path))
            else:
                s = str(item).strip()
                if s == '' or _is_probable_hex(s):
                    continue
                pairs.append((key_path, s.lower()))
    else:
        s = str(obj).strip()
        if s != '' and not _is_probable_hex(s):
            if parent_key:
                pairs.append((parent_key, s.lower()))
            else:
                pairs.append((str(obj), s.lower()))
    return pairs


def _get_alert_dict(alert) -> dict:
    """Lấy dict nội dung của alert.

    Nếu object có thuộc tính `.d` (Alert), trả về đó; nếu là dict, trả về trực tiếp.
    """
    if hasattr(alert, 'd'):
        return alert.d
    if isinstance(alert, dict):
        return alert
    try:
        return vars(alert)
    except Exception:
        return {}


def _get_key_values_for_alert(alert) -> dict:
    """Trích xuất và cache mapping key_path -> set(values) cho một alert.

    Tham số:
    - alert: object alert

    Trả về: dict mapping key_path -> set(values)
    """
    try:
        cached = getattr(alert, '_denoise_key_values', None)
        if cached is not None:
            return cached
    except Exception:
        cached = None

    d = _get_alert_dict(alert)
    pairs = _flatten_to_key_values(d)
    kv = {}
    for k, v in pairs:
        kv.setdefault(k, set()).add(v)
    try:
        setattr(alert, '_denoise_key_values', kv)
    except Exception:
        pass
    return kv


def _get_tokens_for_alert(alert) -> Set[str]:
    """Tạo tập token dạng 'key=val' từ alert và cache trên đối tượng.

    Trả về: set các token (dùng cho bucketing nhanh trong split_groups_by_cohesion).
    """
    try:
        cached = getattr(alert, '_denoise_tokens', None)
        if cached is not None:
            return cached
    except Exception:
        cached = None

    kv = _get_key_values_for_alert(alert)
    tokens = set()
    for k, vals in kv.items():
        for v in vals:
            tokens.add(f"{k}={v}")
    try:
        setattr(alert, '_denoise_tokens', tokens)
    except Exception:
        pass
    return tokens


def calculate_jaccard(a, b, field_weights: dict = None, min_weight: float = 0.05) -> float:
    """Tính Jaccard similarity có trọng số giữa hai alert.

    Mô tả:
    - So sánh theo key-path: nếu hai alert có cùng giá trị ở cùng key thì đó là match.
    - Mỗi key đóng góp theo trọng số (field_weights); nếu không có, dùng 1.0.
    - Các trường thời gian/timestamp bị loại khỏi tính toán.

    Tham số:
    - a, b: hai alert (object hoặc dict)
    - field_weights: dict key_path->weight (tuỳ chọn)
    - min_weight: trọng số tối thiểu cho key chưa xuất hiện trong field_weights

    Trả về: giá trị similarity (float trong [0.0, 1.0]).
    """
    kv_a = _get_key_values_for_alert(a)
    kv_b = _get_key_values_for_alert(b)

    keys = set(kv_a.keys()) | set(kv_b.keys())
    if not keys:
        return 0.0

    if field_weights is None:
        field_weights = {k: 1.0 for k in keys}

    inter_w = 0.0
    union_w = 0.0
    for key in keys:
        if _should_exclude_key(key):
            continue
        wa = field_weights.get(key, min_weight)
        vals_a = kv_a.get(key)
        vals_b = kv_b.get(key)
        if vals_a and vals_b and (vals_a & vals_b):
            inter_w += wa
            union_w += wa
        else:
            if vals_a or vals_b:
                union_w += wa

    if union_w == 0.0:
        return 0.0
    return float(inter_w) / float(union_w)


def compute_field_weights(alerts: List[object], min_weight: float = 0.05) -> dict:
    """Tính trọng số cho mỗi field dựa trên số lượng giá trị khác nhau xuất hiện.

    Quy tắc: weight(k) = max(min_weight, 1.0 / distinct_value_count).

    Tham số:
    - alerts: danh sách alert
    - min_weight: trọng số nhỏ nhất cho mọi field

    Trả về: dict mapping field -> weight
    """
    field_values = {}
    for alert in alerts:
        kv = _get_key_values_for_alert(alert)
        for k, vals in kv.items():
            if _should_exclude_key(k):
                continue
            if not vals:
                continue
            field_values.setdefault(k, set()).update(vals)

    weights = {}
    for k, vals in field_values.items():
        distinct = len(vals) if vals else 1
        w = 1.0 / distinct
        if w < min_weight:
            w = min_weight
        weights[k] = w
    return weights


def calculate_cohesion(group, sample_threshold: int = 1000, sample_size: int = 1000, min_weight: float = 0.05, field_weights: dict = None) -> Tuple[float, int]:
    """Tính cohesion (độ cô đặc nội dung) cho một Group.

    Mô tả:
    - Nếu số alert n trong group <= sample_threshold: tính trung bình chính xác trên tất cả cặp (C(n,2)).
    - Nếu n > sample_threshold: lấy mẫu ngẫu nhiên sample_size alert và ước lượng trung bình trên cặp mẫu.

    Tham số:
    - group: đối tượng Group hoặc list alert
    - sample_threshold, sample_size: tham số giới hạn bùng nổ tính toán
    - min_weight, field_weights: tham số cân nặng field

    Trả về: (cohesion, comparisons) — cohesion (float), số cặp so sánh (int)
    """
    if hasattr(group, 'alerts'):
        alerts = list(group.alerts)
    elif isinstance(group, (list, tuple)):
        alerts = list(group)
    else:
        raise ValueError('Unsupported group type for cohesion calculation')

    n = len(alerts)
    if n < 2:
        return 1.0, 0

    for alert in alerts:
        _get_key_values_for_alert(alert)
    # có trọng số
    if field_weights is None:
        field_weights = compute_field_weights(alerts, min_weight=min_weight)
    #Không trọng số
    # if field_weights is None:
    #     field_weights = compute_uniform_field_weights(alerts)
    comparisons = 0
    total = 0.0

    if n <= sample_threshold:
        for i in range(n):
            ai = alerts[i]
            for j in range(i + 1, n):
                aj = alerts[j]
                total += calculate_jaccard(ai, aj, field_weights=field_weights, min_weight=min_weight)
                comparisons += 1
    else:
        m = min(sample_size, n)
        sample = random.sample(alerts, m)
        for i in range(m):
            ai = sample[i]
            for j in range(i + 1, m):
                aj = sample[j]
                total += calculate_jaccard(ai, aj, field_weights=field_weights, min_weight=min_weight)
                comparisons += 1

    if comparisons == 0:
        return 0.0, 0
    return (total / comparisons), comparisons

def compute_uniform_field_weights(alerts: List[object]) -> dict:
    """
    Tạo trọng số đều cho mọi field: weight(k) = 1.0.
    Dùng cho Jaccard không trọng số.
    """
    keys = set()

    for alert in alerts:
        kv = _get_key_values_for_alert(alert)
        for k in kv.keys():
            if not _should_exclude_key(k):
                keys.add(k)

    return {k: 1.0 for k in keys}

def split_groups_by_cohesion(groups: Iterable, threshold_min: float = 0.3, min_subgroup_size: int = 2, use_field_weights: bool = True) -> Tuple[List, List[object]]:
    """Tách nhóm dựa trên cohesion bằng đồ thị kết nối (connected components).

    Mô tả quy trình:
    - Với mỗi Group G: tính cohesion. Nếu >= threshold_min thì giữ nguyên.
    - Nếu < threshold_min: tạo đồ thị trong các bucket/chunk; nối hai alert khi
      weighted-Jaccard >= threshold_min. Tìm connected components.
    - Component có kích thước >= min_subgroup_size -> thành subgroup mới.
      Ngược lại, đánh dấu alert.noise = True và thu vào noise_alerts.

    Tham số:
    - groups: iterable các Group
    - threshold_min: ngưỡng similarity để nối cạnh
    - min_subgroup_size: kích thước tối thiểu để công nhận subgroup

    Trả về: (new_groups, noise_alerts)
    """
    if nx is None:
        raise ImportError('networkx is required for split_groups_by_cohesion. Please install networkx')
    from clustering.objects import Group

    new_groups: List = []
    noise_alerts: List[object] = []
    comparisons_total = 0
    t0_all = time.time()

    BUCKET_TOKEN_COUNT = 3
    CHUNK_SIZE = 1000

    for grp in groups:
        try:
            alerts = list(grp.alerts)
        except Exception:
            continue

        n = len(alerts)
        # Có trọng số
        field_weights = compute_field_weights(alerts)
        # Không trọng số
        # if use_field_weights:
        #     field_weights = compute_field_weights(alerts)
        # else:
        #     field_weights = compute_uniform_field_weights(alerts)
        
        t0 = time.time()
        #Split theo jaccard có trọng số
        cohesion, comparisons = calculate_cohesion(grp, field_weights=field_weights)
        
        # Split theo jaccard không có trọng số
        # cohesion, comparisons = calculate_cohesion(grp)

        comparisons_total += comparisons
        t1 = time.time()
        logger.info(f"Group {getattr(grp, 'id', '?')}: size={n}, cohesion={cohesion:.4f}, time={t1-t0:.2f}s, comps={comparisons}")

        if cohesion >= threshold_min:
            new_groups.append(grp)
            continue

        if n == 0:
            continue

        buckets = {}
        for alert in alerts:
            toks = sorted(_get_tokens_for_alert(alert))
            key = tuple(toks[:BUCKET_TOKEN_COUNT]) if toks else ('__EMPTY__',)
            buckets.setdefault(key, []).append(alert)

        group_new_subgroups = []
        group_noise = []
        group_comparisons = 0

        for key, bucket_alerts in buckets.items():
            for i in range(0, len(bucket_alerts), CHUNK_SIZE):
                chunk = bucket_alerts[i:i + CHUNK_SIZE]
                m = len(chunk)
                if m == 0:
                    continue
                if m == 1:
                    a = chunk[0]
                    a.noise = True
                    group_noise.append(a)
                    continue

                Gnx = nx.Graph()
                Gnx.add_nodes_from(range(m))

                for ii in range(m):
                    ai = chunk[ii]
                    for jj in range(ii + 1, m):
                        aj = chunk[jj]
                        sim = calculate_jaccard(ai, aj, field_weights=field_weights)
                        group_comparisons += 1
                        comparisons_total += 1
                        if sim >= threshold_min:
                            Gnx.add_edge(ii, jj)

                for comp in nx.connected_components(Gnx):
                    comp_list = [chunk[idx] for idx in comp]
                    if len(comp_list) >= min_subgroup_size:
                        gnew = Group()
                        gnew.add_to_group(comp_list)
                        group_new_subgroups.append(gnew)
                    else:
                        for a in comp_list:
                            a.noise = True
                            group_noise.append(a)

        t_end = time.time()
        logger.info(f"Split group {getattr(grp, 'id', '?')}: orig={n}, subgroups={len(group_new_subgroups)}, noise={len(group_noise)}, comps={group_comparisons}, elapsed={t_end-t0:.2f}s")

        new_groups.extend(group_new_subgroups)
        noise_alerts.extend(group_noise)

        if n > 10000:
            logger.warning(f"Large group {getattr(grp, 'id', '?')} processed: size={n}, total_comparisons={comparisons_total}")

    t_all = time.time()
    logger.info(f"split_groups_by_cohesion: processed {len(list(groups))} groups, total_comparisons={comparisons_total}, total_time={t_all-t0_all:.2f}s")
    return new_groups, noise_alerts
