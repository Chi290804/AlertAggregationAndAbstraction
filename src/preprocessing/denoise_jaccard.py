# denoise_jaccard.py
import re
import time
import random
import logging
from typing import Set, Tuple, List, Iterable
from clustering.objects import Group
import networkx as nx
logger = logging.getLogger(__name__)

# Biểu thức kiểm tra giá trị dạng hex/ngẫu nhiên
HEX_RE = re.compile(r'^(0x)?[0-9a-fA-F\:]{8,}$')
# Các trường timestamp/time sẽ bị loại bỏ khỏi so sánh nội dung
EXCLUDE_KEY_SUBSTR = {"timestamp", "time"}


def _is_probable_hex(s: str) -> bool:
    if not isinstance(s, str):
        return False
    s_clean = re.sub(r"[^0-9a-fA-F]", "", s.strip())
    return len(s_clean) >= 8 and bool(re.fullmatch(r"[0-9a-fA-F]+", s_clean))


def _should_exclude_key(key: str) -> bool:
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
    if hasattr(alert, 'd'):
        return alert.d
    if isinstance(alert, dict):
        return alert
    try:
        return vars(alert)
    except Exception:
        return {}


def _get_key_values_for_alert(alert) -> dict:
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


def calculate_cohesion(group, sample_threshold: int = 1000, sample_size: int = 1000, min_weight: float = 0.05, field_weights: dict = None, use_field_weights: bool = True) -> Tuple[float, int]:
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
    # Bản gốc
    # if field_weights is None:
    #     field_weights = compute_field_weights(alerts, min_weight=min_weight)
    
    if field_weights is None:
        field_weights = build_field_weights(
            alerts,
            use_field_weights=use_field_weights,
            min_weight=min_weight
        )
        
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
    keys = set()

    for alert in alerts:
        kv = _get_key_values_for_alert(alert)
        for k in kv.keys():
            if not _should_exclude_key(k):
                keys.add(k)

    return {k: 1.0 for k in keys}

def build_field_weights(
    alerts: List[object],
    use_field_weights: bool = True,
    min_weight: float = 0.05
) -> dict:
    if use_field_weights:
        return compute_field_weights(alerts, min_weight=min_weight)
    return compute_uniform_field_weights(alerts)

def split_groups_by_cohesion(groups: Iterable, threshold_min: float = 0.3, min_subgroup_size: int = 2, use_field_weights: bool = True) -> Tuple[List, List[object]]:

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
        # Bản cũ
        # field_weights = compute_field_weights(alerts)
        
        field_weights = build_field_weights(
            alerts,
            use_field_weights=use_field_weights,
            min_weight=0.05
        )
        t0 = time.time()
        cohesion, comparisons = calculate_cohesion(grp, field_weights=field_weights, use_field_weights=use_field_weights)

        comparisons_total += comparisons
        t1 = time.time()
        # logger.info(f"Group {getattr(grp, 'id', '?')}: size={n}, cohesion={cohesion:.4f}, time={t1-t0:.2f}s, comps={comparisons}")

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
