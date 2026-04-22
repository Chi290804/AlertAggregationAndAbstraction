#!/usr/bin/env python3
"""
Evaluate denoising parameter combinations across noise levels and record summary metrics.

Writes CSV: data/out/noise/denoise_sweep_summary.csv

Default grid (modifiable in script):
 - denoise_method: non_overlap, 50overlap, 75overlap
 - denoise_window: 5,10,20
 - denoise_threshold: 0.6,0.7,0.8
 - use_attribute_scorer: True/False
 - soft_denoising: True

This script runs the full training/testing pipeline (same logic as noise_evaluate.py)
and records a macro-F1 summary per parameter combo and noise level.
"""

import sys
import os
import time
import csv
import random
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from preprocessing import label
from preprocessing import read_input
from preprocessing import denoise_jaccard as dj
from clustering import time_delta_group
from merging.objects import MetaAlertManager, KnowledgeBase


def compute_metrics_from_groups(groups_dict, files, deltas, threshold, min_alert_match_similarity, max_val_limit, min_key_occurrence, min_val_occurrence, bag_limit, alignment_weight):
  """Run training/testing folds and return macro-F1 and summary counts."""
  labels = ['nmap', 'nikto', 'vrfy', 'hydra', 'upload', 'exploit', 'non-attack', 'multiple', 'noise']

  # Init accumulators
  tp = {delta: {lab:0 for lab in labels} for delta in deltas}
  fp = {delta: {lab:0 for lab in labels} for delta in deltas}
  tn = {delta: {lab:0 for lab in labels} for delta in deltas}
  fn = {delta: {lab:0 for lab in labels} for delta in deltas}
  total_alerts = {delta:0 for delta in deltas}
  total_groups = {delta:0 for delta in deltas}
  total_meta_alerts = {delta:0 for delta in deltas}
  total_meta_alerts_alerts = {delta:0 for delta in deltas}

  for test_data in range(len(files)):
    kb = KnowledgeBase(max_groups_per_meta_alert)
    mam = MetaAlertManager(kb)

    # TRAIN
    for file_group_index, delta_dicts in groups_dict.items():
      if file_group_index == test_data:
        continue
      for delta, groups in delta_dicts.items():
        for group in groups:
          label.label_group(group)
          force_label = None
          if train_only_same_labels:
            force_label = group.attacks
          mam.add_to_meta_alerts(group, delta, threshold, min_alert_match_similarity=min_alert_match_similarity, max_val_limit=max_val_limit, min_key_occurrence=min_key_occurrence, min_val_occurrence=min_val_occurrence, w=w, alignment_weight=alignment_weight, force_label=force_label)
          kb.add_group_delta(group, delta)

    # TEST
    for file_group_index, delta_dicts in groups_dict.items():
      if file_group_index != test_data:
        continue
      for delta, groups in delta_dicts.items():
        total_groups[delta] += len(groups)
        for group in groups:
          total_alerts[delta] += len(group.alerts)
          label.label_group(group)
          meta_alert, similarity = mam.get_most_similar_meta_alert(group, delta, threshold, min_alert_match_similarity=min_alert_match_similarity, max_val_limit=max_val_limit, min_key_occurrence=min_key_occurrence, min_val_occurrence=min_val_occurrence, bag_limit=bag_limit, w=w, alignment_weight=alignment_weight)

          if len(group.attacks) > 1:
            group_attacks = 'multiple'
          else:
            group_attacks = list(group.attacks)[0]

          if similarity < min_group_match_similarity:
            meta_attacks = 'non-attack'
          elif len(meta_alert.alert_group.attacks) > 1:
            meta_attacks = 'multiple'
          else:
            meta_attacks = list(meta_alert.alert_group.attacks)[0]

          if group_attacks == meta_attacks:
            tp[delta][group_attacks] += 1
            for l in labels:
              if l != group_attacks:
                tn[delta][l] += 1
          else:
            fn[delta][group_attacks] += 1
            fp[delta][meta_attacks] += 1
            for l in labels:
              if l != group_attacks and l != meta_attacks:
                tn[delta][l] += 1

  # Compute macro-F1 across labels for each delta (we only have one delta typically)
  results = {}
  for delta in deltas:
    f1_list = []
    prec_list = []
    rec_list = []
    for l in labels:
      tpv = tp[delta][l]
      fpv = fp[delta][l]
      fnv = fn[delta][l]
      if tpv == 0 and fpv == 0:
        prec = 0.0
      else:
        prec = tpv / (tpv + fpv)
      if tpv == 0 and fnv == 0:
        rec = 0.0
      else:
        rec = tpv / (tpv + fnv)
      if tpv == 0 and (fpv + fnv) == 0:
        f1 = 0.0
      else:
        f1 = tpv / (tpv + 0.5 * (fpv + fnv))
      f1_list.append(f1)
      prec_list.append(prec)
      rec_list.append(rec)
    macro_f1 = sum(f1_list) / len(f1_list) if len(f1_list) > 0 else 0.0
    results[delta] = {
      'macro_f1': macro_f1,
      'macro_prec': sum(prec_list)/len(prec_list) if len(prec_list)>0 else 0.0,
      'macro_rec': sum(rec_list)/len(rec_list) if len(rec_list)>0 else 0.0,
      'total_groups': total_groups[delta],
      'total_alerts': total_alerts[delta]
    }
  return results


if __name__ == '__main__':
  # Configuration copied / simplified from noise_evaluate.py
  files = [['data/ossec/ossec_cup.json', 'data/aminer/aminer_cup.txt'], ['data/ossec/ossec_onion.json', 'data/aminer/aminer_onion.txt'], ['data/ossec/ossec_insect.json', 'data/aminer/aminer_insect.txt'], ['data/ossec/ossec_spiral.json', 'data/aminer/aminer_spiral.txt']]
  input_type = None
  deltas = [5]
  threshold = 0.3
  max_val_limit = 10
  min_key_occurrence = 0.1
  min_val_occurrence = 0.1
  bag_limit = 2000
  alignment_weight = 0.1
  max_groups_per_meta_alert = 25
  train_only_same_labels = True
  min_alert_match_similarity = None
  if min_alert_match_similarity is None:
    min_alert_match_similarity_val = threshold
  else:
    min_alert_match_similarity_val = min_alert_match_similarity
  min_group_match_similarity = 0.1

  noises = [0.0, 0.01, 0.05, 0.1, 0.5, 1, 5, 10, 50, 100, 500] 

  # Parameter grid (adjust as needed)
  denoise_methods = ['non_overlap', '50overlap', '75overlap']
  denoise_windows = [5, 10, 20]
  denoise_thresholds = [0.5, 0.6, 0.7, 0.8]
  use_attribute_options = [False, True]
  soft_options = [True, False]
  group_noise_frac_thresholds = [0.3, 0.5, 0.7]
  group_min_group_sizes = [1, 3, 5]

  # Search strategy: 'grid' for exhaustive grid search, 'random' for random search.
  # Random search samples `random_iterations` unique parameter combinations (excluding already-completed).
  search_strategy = 'random'  # 'grid' or 'random'
  random_iterations = 200
  random_seed = 42

  os.makedirs('data/out/noise', exist_ok=True)
  out_csv = 'data/out/noise/denoise_sweep_summary.csv'

  header = ['method','window','threshold','use_attribute_scorer','soft_denoising','group_noise_frac_threshold','group_min_group_size','noise','delta','macro_f1','macro_prec','macro_rec','total_groups','total_alerts']

  # Read existing CSV (if present) to build a set of completed parameter combinations
  completed = set()
  file_exists = os.path.exists(out_csv)
  if file_exists:
    try:
      with open(out_csv, 'r', newline='', encoding='utf-8') as fr:
        reader = csv.reader(fr)
        first = next(reader, None)
        # if first row is header, skip; otherwise treat as data
        if first and 'method' in [c.strip().lower() for c in first]:
          pass
        else:
          if first and len(first) >= 8:
            try:
              method_r = first[0]
              window_r = int(first[1])
              threshold_r = float(first[2])
              use_attr_r = first[3].strip().lower() == 'true'
              soft_r = first[4].strip().lower() == 'true'
              group_noise_frac_r = float(first[5])
              group_min_group_size_r = int(first[6])
              noise_r = float(first[7])
              completed.add((method_r, window_r, threshold_r, use_attr_r, soft_r, group_noise_frac_r, group_min_group_size_r, noise_r))
            except Exception:
              pass
        for row in reader:
          if not row or len(row) < 8:
            continue
          try:
            method_r = row[0]
            window_r = int(row[1])
            threshold_r = float(row[2])
            use_attr_r = row[3].strip().lower() == 'true'
            soft_r = row[4].strip().lower() == 'true'
            group_noise_frac_r = float(row[5])
            group_min_group_size_r = int(row[6])
            noise_r = float(row[7])
            completed.add((method_r, window_r, threshold_r, use_attr_r, soft_r, group_noise_frac_r, group_min_group_size_r, noise_r))
          except Exception:
            continue
    except Exception as e:
      print(f"Warning: failed to read existing CSV for resume detection: {e}", flush=True)

  # Open CSV for appending so we don't lose previous progress
  with open(out_csv, 'a', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    if not file_exists:
      writer.writerow(header)

    # Build parameter iterator according to chosen strategy
    if search_strategy == 'grid':
      total_runs = len(denoise_methods)*len(denoise_windows)*len(denoise_thresholds)*len(use_attribute_options)*len(soft_options)*len(group_noise_frac_thresholds)*len(group_min_group_sizes)*len(noises)
      param_iter = product(denoise_methods, denoise_windows, denoise_thresholds, use_attribute_options, soft_options, group_noise_frac_thresholds, group_min_group_sizes, noises)
    else:
      random.seed(random_seed)
      total_runs = random_iterations
      # Generate up to `random_iterations` unique configs not already completed
      param_iter = []
      generated = set()
      attempts = 0
      max_attempts = random_iterations * 10
      while len(param_iter) < random_iterations and attempts < max_attempts:
        attempts += 1
        method = random.choice(denoise_methods)
        window = random.choice(denoise_windows)
        dth = random.choice(denoise_thresholds)
        use_attr = random.choice(use_attribute_options)
        soft = random.choice(soft_options)
        group_noise_frac_threshold = random.choice(group_noise_frac_thresholds)
        group_min_group_size = random.choice(group_min_group_sizes)
        noise = random.choice(noises)
        try:
          key_typed = (method, int(window), float(dth), bool(use_attr), bool(soft), float(group_noise_frac_threshold), int(group_min_group_size), float(noise))
        except Exception:
          key_typed = (method, window, dth, use_attr, soft, group_noise_frac_threshold, group_min_group_size, noise)
        if key_typed in completed or key_typed in generated:
          continue
        generated.add(key_typed)
        param_iter.append((method, window, dth, use_attr, soft, group_noise_frac_threshold, group_min_group_size, noise))
      if len(param_iter) < random_iterations:
        print(f"Warning: generated only {len(param_iter)} unique random configs (requested {random_iterations})", flush=True)
    run_idx = 0
    start_all = time.time()
    for entry in param_iter:
      method, window, dth, use_attr, soft, group_noise_frac_threshold, group_min_group_size, noise = entry
      run_idx += 1
      # create a typed key for comparison with completed set
      try:
        key = (method, int(window), float(dth), bool(use_attr), bool(soft), float(group_noise_frac_threshold), int(group_min_group_size), float(noise))
      except Exception:
        key = (method, window, dth, use_attr, soft, group_noise_frac_threshold, group_min_group_size, noise)

      if key in completed:
        print(f"[Sweep {run_idx}/{total_runs}] SKIP already done: method={method} window={window} thr={dth} attr={use_attr} soft={soft} grp_frac={group_noise_frac_threshold} grp_min={group_min_group_size} noise={noise}", flush=True)
        continue

      print(f"[Sweep {run_idx}/{total_runs}] method={method} window={window} thr={dth} attr={use_attr} soft={soft} grp_frac={group_noise_frac_threshold} grp_min={group_min_group_size} noise={noise}", flush=True)
      try:
        t0 = time.time()
        groups_dict = read_input.read_input(files, deltas, input_type, noise, enable_denoising=True, denoise_method=method, denoise_window=window, denoise_threshold=dth, use_attribute_scorer=use_attr, soft_denoising=soft, group_noise_frac_threshold=group_noise_frac_threshold, group_min_group_size=group_min_group_size)

        # Compute field importance weights from all alerts
        all_alerts = []
        for file_idx, delta_dict in groups_dict.items():
          for delta_key, groups in delta_dict.items():
            for g in groups:
              for alert in g.alerts:
                all_alerts.append(alert)
        field_variance = dj.compute_field_variance(all_alerts)
        field_weights = dj.score_field_importance(field_variance)
        # Keep timestamp-like keys at zero weight
        for ts_k in ['timestamp', 'Timestamp', 'timestamps', 'Timestamps']:
          if ts_k in field_weights:
            field_weights[ts_k] = 0.0
        # Override global w used by matching
        w = field_weights

        # export to compute metrics
        results = compute_metrics_from_groups(groups_dict, files, deltas, threshold, min_alert_match_similarity_val, max_val_limit, min_key_occurrence, min_val_occurrence, bag_limit, alignment_weight)
        # write per-delta rows (deltas usually single)
        for delta_key, stats in results.items():
          writer.writerow([method, window, dth, use_attr, soft, group_noise_frac_threshold, group_min_group_size, noise, delta_key, f"{stats['macro_f1']:.6f}", f"{stats['macro_prec']:.6f}", f"{stats['macro_rec']:.6f}", stats['total_groups'], stats['total_alerts']])
          f.flush()
        # mark as completed so restarts skip it
        completed.add(key)
        print(f"  -> done in {time.time()-t0:.2f}s; macro_f1={results[deltas[0]]['macro_f1']:.4f}", flush=True)
      except Exception as e:
        print(f"  ERROR for config method={method} window={window} thr={dth} attr={use_attr} soft={soft} noise={noise}: {e}", flush=True)

    print(f"Sweep complete in {time.time()-start_all:.2f}s. Summary written to {out_csv}")
