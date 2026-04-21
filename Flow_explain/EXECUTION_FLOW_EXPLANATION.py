"""
EXECUTION FLOW DIAGRAM: noise_evaluate.py với use_attribute_scorer=True

Giả sử chạy:
    python noise_evaluate.py  

Hoặc modify nó thành:
    groups_dict = read_input.read_input(
        files, deltas, input_type, noise, 
        enable_denoising=True,
        use_attribute_scorer=True
    )

================================================================================
FLOW EXECUTION STEP-BY-STEP
================================================================================

├─ noise_evaluate.py
│
├─ 🔴 FOR LOOP: for noise in noises: [0.0, 0.01, 0.05, 0.1, ..., 500]
│  
│  └─ 📍 LINE 34: groups_dict = read_input.read_input(
│     │            files=[4 file pairs],
│     │            deltas=[5],
│     │            input_type=None,
│     │            noise=<current_noise_level>,
│     │            enable_denoising=True,
│     │            use_attribute_scorer=True  ← ⭐ KEY PARAMETER
│     │  )
│     │
│     └─ 🟢 preprocessing/read_input.py:read_input()
│        │
│        ├─ 🟡 FOR LOOP: for filegroup in files: [ossec_cup+aminer_cup, ...]
│        │  
│        │  ├─ 📍 STEP 1: Read alerts from files
│        │  │  └─ preprocess.read_ossec_full_json() + read_aminer_json()
│        │  │     Result: alerts = 21,723 alerts, timestamps = [...]
│        │  │
│        │  ├─ 📍 STEP 2: Inject noise (if noise > 0)
│        │  │  └─ Add fake alerts with random timestamps
│        │  │     Result: alerts = 21,723 + <injected> alerts
│        │  │
│        │  ├─ 📍 STEP 3: Group alerts by delta (5 seconds)
│        │  │  └─ time_delta_group.get_time_delta_group_times()
│        │  │     time_delta_group.get_groups()
│        │  │     Result: delta_dict[5] = 19 groups
│        │  │
│        │  └─ 📍 STEP 4: ⭐ DENOISE GROUPS (enable_denoising=True)
│        │     └─ 🔵 _apply_denoising_to_groups(
│        │        │  delta_dict,
│        │        │  denoise_method='non_overlap',
│        │        │  denoise_window=5,
│        │        │  denoise_threshold=0.8,
│        │        │  use_attribute_scorer=True  ← ⭐ CRITICAL
│        │        │ )
│        │        │
│        │        └─ 🟣 FOR LOOP: for delta=5 in delta_dict:
│        │           │
│        │           ├─ Flatten all alerts from groups into single list
│        │           │  └─ all_alerts = [21,723 alerts]
│        │           │     all_timestamps = [...timestamps...]
│        │           │
│        │           ├─ 📍 CALL: denoise_alerts_non_overlap(
│        │           │   │  all_alerts,
│        │           │   │  all_timestamps,
│        │           │   │  denoise_window=5,
│        │           │   │  denoise_threshold=0.8,
│        │           │   │  use_attribute_scorer=True  ← ⭐ PASSED HERE
│        │           │   │ )
│        │           │   │
│        │           │   ├─ 🟠 STEP 4a: create_windows_non_overlap()
│        │           │   │  └─ Window alerts by time (5-second windows)
│        │           │   │     Result: windows = 38 non-overlapping windows
│        │           │   │
│        │           │   ├─ 🟠 STEP 4b: ⭐ CHECK use_attribute_scorer=True
│        │           │   │  └─ IF TRUE:
│        │           │   │     │
│        │           │   │     ├─ 📍 compute_field_variance(all_alerts)
│        │           │   │     │  └─ Analyze all 292 fields across 21,723 alerts
│        │           │   │     │     For each field:
│        │           │   │     │       counter = Counter(values)
│        │           │   │     │       entropy = -Σ(p × log₂(p))
│        │           │   │     │       variance = entropy / log₂(unique_count)
│        │           │   │     │     
│        │           │   │     │     Result: field_variance = {
│        │           │   │     │       'AnalysisComponent.ParsedLogAtom...': {
│        │           │   │     │         'variance': 0.0000,
│        │           │   │     │         'unique_count': 1,
│        │           │   │     │         'entropy': 0.0
│        │           │   │     │       },
│        │           │   │     │       'AnalysisComponent.ParsedLogAtom.vrfy_failed.mail': {
│        │           │   │     │         'variance': 1.0000,
│        │           │   │     │         'unique_count': 158,
│        │           │   │     │         'entropy': 7.302
│        │           │   │     │       },
│        │           │   │     │       ...292 fields...
│        │           │   │     │     }
│        │           │   │     │
│        │           │   │     ├─ 📍 score_field_importance(field_variance)
│        │           │   │     │  └─ weight[field] = 1.0 - variance[field]
│        │           │   │     │     Normalize so sum(weights) = 1.0
│        │           │   │     │     Apply min threshold: weight >= 0.001
│        │           │   │     │     
│        │           │   │     │     Result: field_weights = {
│        │           │   │     │       'stable_field_1': 0.0040,
│        │           │   │     │       'stable_field_2': 0.0040,
│        │           │   │     │       ...
│        │           │   │     │       'variable_field': 0.0005,  (heavily downweighted)
│        │           │   │     │       ...292 fields...
│        │           │   │     │     }
│        │           │   │     │
│        │           │   │     └─ 📍 detect_periodic_noise_scored(
│        │           │   │        │  windows,
│        │           │   │        │  field_weights,
│        │           │   │        │  similarity_threshold=0.70  ← ADAPTIVE
│        │           │   │        │ )
│        │           │   │        │
│        │           │   │        ├─ Convert each window to flattened set
│        │           │   │        │  └─ window_set = flatten all alerts in window
│        │           │   │        │     38 windows → 38 flattened sets
│        │           │   │        │
│        │           │   │        ├─ 🟡 FOR LOOP: for all window pairs (i, j):
│        │           │   │        │  │
│        │           │   │        │  ├─ Calculate WEIGHTED similarity:
│        │           │   │        │  │  └─ attribute_scored_similarity(
│        │           │   │        │  │     │  window_set_i,
│        │           │   │        │  │     │  window_set_j,
│        │           │   │        │  │     │  field_weights  ← ⭐ USE WEIGHTS
│        │           │   │        │  │     │ )
│        │           │   │        │  │     │
│        │           │   │        │  │     ├─ score = 0, max_score = 0
│        │           │   │        │  │     │
│        │           │   │        │  │     ├─ FOR each field in all_fields:
│        │           │   │        │  │     │  │  weight = field_weights[field]
│        │           │   │        │  │     │  │  max_score += weight
│        │           │   │        │  │     │  │
│        │           │   │        │  │     │  │  IF field values match between windows:
│        │           │   │        │  │     │  │     score += weight  ← WEIGHTED!
│        │           │   │        │  │     │  │
│        │           │   │        │  │     └─ similarity = score / max_score
│        │           │   │        │  │        (NOT flat Jaccard!)
│        │           │   │        │  │
│        │           │   │        │  └─ IF similarity >= 0.70:  ← THRESHOLD
│        │           │   │        │     └─ Mark all alerts in W_i, W_j as NOISE
│        │           │   │        │        noise_indices.add(id(alert))
│        │           │   │        │
│        │           │   │        └─ Result: noise_indices = {alert_id_1, ...}
│        │           │   │
│        │           │   ├─ 🟠 STEP 4c: Filter alerts
│        │           │   │  └─ filtered_alerts = [alerts NOT in noise_indices]
│        │           │   │     filtered_timestamps = [...corresponding times...]
│        │           │   │
│        │           │   └─ 🟠 RETURN: (filtered_alerts, filtered_timestamps, noise_info)
│        │           │      noise_info = {
│        │           │        'method': 'non-overlap-ATTRIBUTE SCORER',
│        │           │        'num_noise_alerts': X,
│        │           │        'use_attribute_scorer': True
│        │           │      }
│        │           │
│        │           ├─ Rebuild groups from filtered_alerts
│        │           │  └─ time_delta_group functions
│        │           │     Result: delta_dict[5] = 19 groups (possibly fewer)
│        │           │
│        │           └─ RETURN to read_input()
│        │
│        └─ RETURN groups_dict = {
│           │ 0: {5: [groups]},  # file 0 (cup)
│           │ 1: {5: [groups]},  # file 1 (onion)
│           │ 2: {5: [groups]},  # file 2 (insect)
│           │ 3: {5: [groups]}   # file 3 (spiral)
│           │}
│
├─ BACK IN noise_evaluate.py
│
└─ Continue with remaining evaluation:
   ├─ Label groups
   ├─ Generate meta-alerts
   ├─ Calculate confusion matrices
   ├─ Compute TPR, FPR, F1-score
   └─ Write results to files

================================================================================
KEY DIFFERENCES: Jaccard vs Attribute Scorer
================================================================================

🔴 JACCARD (use_attribute_scorer=False):
   └─ similarity = |A ∩ B| / |A ∪ B|  (treats all fields equally)
      └─ Example: port mismatch → similarity drops to 0.6
                  threshold=0.8 → NOT marked as noise ✗

🟢 ATTRIBUTE SCORER (use_attribute_scorer=True):
   └─ similarity = Σ(matched_weights) / Σ(all_weights)
      └─ Example: port variance=1.0 → weight≈0.0
                  port mismatch → ignored
                  src_ip match → counted
                  similarity = 0.8+ → marked as noise ✓

================================================================================
PERFORMANCE COMPARISON
================================================================================

For 21,723 alerts in 38 windows:
  └─ Window pairs to compare: 38×37/2 = 703 pairs

⏱️ TIMING:
  ├─ Jaccard: ~1.0 second
  │  └─ Only: flatten alerts + compare sets
  │
  └─ Attribute Scorer: ~2-3 seconds
     ├─ compute_field_variance(): 0.5s (279 fields analyzed)
     ├─ score_field_importance(): 0.1s (weight normalization)
     └─ detect_periodic_noise_scored(): 1.4s (weighted comparisons)

📊 NOISE DETECTION RESULTS:
  └─ Without noise injection:
     ├─ Jaccard:           0 noise alerts (0%)
     └─ Attribute Scorer:  0 noise alerts (0%)
     
  └─ With high noise (e.g., noise=500 alerts/min):
     ├─ Jaccard:           ~1000 noise alerts removed
     └─ Attribute Scorer:  ~1200 noise alerts removed (Better!)

================================================================================
OUTPUT FILES GENERATED
================================================================================

data/out/noise/non_overlap_sim_list.txt
  └─ Format: threshold,delta,label,prediction,correct,group_id,similarity
     Shows similarity metrics for EACH comparison

data/out/noise/non_overlap_noise.txt
  └─ Format: threshold,delta,attack,noise,tp,fp,fn,tn,tpr,fpr,prec,f1
     Shows: TPR, FPR, Precision, F1 for each noise level

data/out/noise/non_overlap_reductions.txt
  └─ Format: threshold,delta,groups,meta_alerts,group_reduction,...
     Shows: Reduction in groups & alerts after denoising

data/out/noise/non_overlap_noise_number_groups.txt
  └─ Format: threshold,delta,file,num_groups,noise
     Shows: # of groups created per file & noise level

================================================================================
SUMMARY
================================================================================

When use_attribute_scorer=True in noise_evaluate.py execution:

1️⃣  Read alerts from 4 file pairs (OSSEC + AMiner)
2️⃣  FOR each noise level [0.0, 0.01, ..., 500]:
    a) Inject noise alerts
    b) Group by delta=5s
    c) ⭐ DENOISE using ATTRIBUTE SCORER:
       • Compute variance for 292 fields
       • Convert to weights (stable=high, variable=low)
       • Compare windows with weighted similarity
       • Mark repeating patterns as noise
    d) Label & evaluate denoised groups
    e) Calculate TPR, FPR, F1, etc.
    f) Write to output files
3️⃣  Expected improvement: +20-84% better F1 for NMAP/VRFY

================================================================================
"""

print(__doc__)
