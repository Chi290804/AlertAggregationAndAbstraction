import time
import random
from preprocessing import preprocess, denoise_jaccard
from clustering import time_delta_group
import random
from dateutil import parser

def fuse_groups(groups_unsorted, times_unsorted, delta):
    # This function merges groups where the first alert in each group is at most delta seconds apart
    fused_groups = []
    fused_group = None
    fused_times = []
    fused_time = ()
    prev_time = None
    # Need to sort group occurrences by first alert to ensure that groups are correct formed, otherwise a group that acts as a link between two groups could occur later on
    for group, times in sorted(zip(groups_unsorted, times_unsorted), key=lambda pair: pair[1][0]):
      if prev_time is None:
        fused_group = group
        fused_time = times
      elif times[0] < prev_time + delta:
        fused_group.add_to_group(group.alerts)
        fused_time = (fused_time[0], times[1])
      else:
        fused_groups.append(fused_group)
        fused_group = group
        fused_times.append(fused_time)
        fused_time = times
      prev_time = times[0]
    fused_groups.append(fused_group)
    return fused_groups, fused_times

def read_input(files, deltas, input_type, noise=0.0, group_strategy='delta', group_type=[], enable_denoising=False, denoise_method='non_overlap', denoise_window=10, denoise_threshold=0.8, group_cohesion_threshold=0.3):
  """
  Read and group alerts with optional Jaccard denoising.
  
  Parameters:
    enable_denoising (bool): Enable Jaccard denoising (default: False)
    denoise_method (str): 'none', 'non_overlap', '50overlap', '75overlap' (default: '50overlap')
    denoise_window (int): Window size in seconds (default: 5)
    denoise_threshold (float): Jaccard similarity threshold (default: 0.8)
  
  Returns:
    groups_dict: Dictionary of grouped alerts
  """
  t_start = time.time()
  groups_dict = {}
  for filegroup in files:
    t_file_start = time.time()
    alerts = []
    timestamps = []
    # 1. Giai đoạn đọc file
    for f in filegroup:
      f_parts = f.split('/')[-1].split('.')[0].split('_')
      # Alert files are sometimes named fox_aminer or aminer_cup; i.e., relevant IDS name is either first or second and needs to be extracted
      if f_parts[0] == "aminer" or f_parts[0] == "wazuh" or f_parts[0] == "ossec":
        file_type = f_parts[0]
      else:
        file_type = f_parts[1]
      if input_type == 'aminer' or file_type == 'aminer':
        file_alerts, file_timestamps = preprocess.read_aminer_json(f)
      elif input_type == 'ossec' or file_type == 'ossec' or input_type == 'wazuh' or file_type == 'wazuh':
        file_alerts, file_timestamps = preprocess.read_ossec_full_json(f)
      else:
        print('Unknown file type ' + str(file_type) + '. Please specify input_type. Aborting.')
        break
      if len(file_alerts) != len(file_timestamps):
        print('Alerts and timestamps are diverging, something went wrong during input file preprocessing!')
        break
      alerts.extend(file_alerts)
      timestamps.extend(file_timestamps)
    print(f"--- [LOG] Read {len(alerts)} alerts from {filegroup} (Time: {time.time() - t_file_start:.2f}s)")
    # 2. Giai đoạn tiêm nhiễu (Dễ nghẽn nếu noise cao)
    if noise != 0.0:
      # Noise specifies the average amount of injected false alarms per minute, measured from first to last occurring alert
      t_noise_start = time.time()
      max_ts = max(timestamps)
      min_ts = min(timestamps)
      number_to_inject = (max_ts - min_ts) / 60.0 * noise
      print(f"--- [LOG] Injecting {number_to_inject} noise alerts...")
      
      sample_alerts = random.sample(alerts, min(100, len(alerts)))
      while number_to_inject > 0:
        number_to_inject -= 1
        new_alert = random.choice(sample_alerts).get_alert_clone()
        new_alert.noise = True
        alerts.append(new_alert)
        timestamps.append(random.uniform(min_ts, max_ts))
      print(f"--- [LOG] Noise injection completed (Time: {time.time() - t_noise_start:.2f}s)")
    # 3. Giai đoạn gom nhóm
    deltas.sort() # deltas have to be sorted for correct group subgroups and supergroup!
    delta_dict = {}
    prev_groups = None
    t_group_start = time.time()
    if group_strategy == 'delta':
      for delta in deltas:
        t_delta_step = time.time()
        group_times = time_delta_group.get_time_delta_group_times(timestamps, delta)
        groups = time_delta_group.get_groups(alerts, timestamps, group_times)
        # After initial time-based grouping, optionally apply cohesion-based filtering
        if group_cohesion_threshold is not None and group_cohesion_threshold > 0:
          try:
            print(f"--- [COHESION] Delta {delta}: running cohesion filter on {len(groups)} groups (threshold={group_cohesion_threshold})")
            t_cohesion_start = time.time()
            filtered_groups, noise_alerts = denoise_jaccard.split_groups_by_cohesion(groups, threshold_min=group_cohesion_threshold)
            t_cohesion_elapsed = time.time() - t_cohesion_start
            if len(filtered_groups) != len(groups):
              print(f"--- [COHESION] Delta {delta}: groups {len(groups)} -> {len(filtered_groups)} after cohesion filtering, noise alerts removed: {len(noise_alerts)} (time: {t_cohesion_elapsed:.3f}s)")
            else:
              print(f"--- [COHESION] Delta {delta}: cohesion ran, groups unchanged, noise alerts removed: {len(noise_alerts)} (time: {t_cohesion_elapsed:.3f}s)")
            if len(noise_alerts) > 0:
              sample_ids = [id(a) for a in noise_alerts[:5]]
              print(f"--- [COHESION] sample noise alert ids (first 5): {sample_ids}")
            groups = filtered_groups
          except Exception as e:
            print(f"--- [COHESION] Error during cohesion filtering: {e} - skipping cohesion step")
        if prev_groups is None:
          prev_groups = groups # Initial pass, i.e., groups with smallest delta
        else:
          time_delta_group.find_group_connections(prev_groups, groups)
          prev_groups = groups # Use group in next iteration when delta is one step larger
        print('delta = ' + str(delta) + ': ' + str(len(groups)) + ' groups in ' + str(filegroup))
        # Debugging output: Print each group interval with number of alerts per group
        #for group_time in group_times:
        #  print(str(group_time) + ': ' + str(len(groups[group_times.index(group_time)].alerts)))
        delta_dict[delta] = groups
        print(f"--- [LOG] Delta {delta}: {len(groups)} groups created (Step Time: {time.time() - t_delta_step:.2f}s)")
    elif group_strategy == 'type':
      # First, split groups and group times by type.
      t_type_start = time.time()
      alerts_type = {}
      timestamps_type = {}
      for i, alert in enumerate(alerts):
        for group_type_path in group_type:
          parts = group_type_path.split('.')
          alert_obj = alert.d
          not_found = False
          for part in parts:
            if part in alert_obj:
              alert_obj = alert_obj[part]
            else:
              not_found = True
              break
          if not_found:
              continue
          # When this point is reached, the type has been found in the alert
          if alert_obj not in alerts_type:
            alerts_type[alert_obj] = []
            timestamps_type[alert_obj] = []
          alerts_type[alert_obj].append(alert)
          timestamps_type[alert_obj].append(timestamps[i])
          # No need to check other group_types, break to get to next alert
          break
      for delta in deltas:
        group_times_list = []
        groups_list = []
        # Second, apply delta-based grouping on timestamps of each type
        for alert_type, ts_type in timestamps_type.items():
          group_times = time_delta_group.get_time_delta_group_times(ts_type, delta)
          groups = time_delta_group.get_groups(alerts_type[alert_type], ts_type, group_times)
          # Debugging output: Print each alert type with the number of alerts and number of groups
          #print(alert_type, len(ts_type), len(groups))
          group_times_list.extend(group_times)
          groups_list.extend(groups)
        # Third, fuse groups across types where the first alert occurs close in time
        fused_groups, fused_times = fuse_groups(groups_list, group_times_list, delta)
        print('delta = ' + str(delta) + ': ' + str(len(fused_groups)) + ' groups in ' + str(filegroup))
        delta_dict[delta] = fused_groups
      print(f"--- [LOG] Type-based grouping completed (Time: {time.time() - t_type_start:.2f}s)")
    elif group_strategy == 'bayes':
      t_bayes_start = time.time()
      group_times = time_delta_group.get_time_bayes_group_times(timestamps)
      groups = time_delta_group.get_groups(alerts, timestamps, group_times)
      print(' * ' + str(len(groups)) + ' groups in ' + str(filegroup))
      delta_dict[-1] = groups
      print(f"--- [LOG] Bayes-based grouping completed (Time: {time.time() - t_bayes_start:.2f}s)")

    else:
      print('WARNING: Unknown group_strategy ' + str(group_strategy) + '. Aborting.')
    
    # Apply Jaccard denoising if enabled
    # 4. Giai đoạn khử nhiễu
    if enable_denoising and denoise_method != 'none':
      t_denoise_start = time.time()
      print(f"--- [LOG] Applying Jaccard denoising ({denoise_method})...")
      delta_dict = _apply_denoising_to_groups(delta_dict, denoise_method, denoise_window, denoise_threshold, filegroup)
      print(f"--- [LOG] Denoising finished (Time: {time.time() - t_denoise_start:.2f}s)")    
    groups_dict[files.index(filegroup)] = delta_dict
  print(f"=== [TOTAL] read_input finished in {time.time() - t_start:.2f}s ===")
  return groups_dict

def _apply_denoising_to_groups(delta_dict, denoise_method, denoise_window, denoise_threshold, filegroup):
  """
  Apply Jaccard denoising to groups within each delta.
  
  Args:
    delta_dict: Dictionary where key=delta, value=list of groups
    denoise_method: Which denoising method to use
    denoise_window: Window size for denoising
    denoise_threshold: Jaccard threshold for denoising
    filegroup: Filegroup identifier for logging
  
  Returns:
    Modified delta_dict with denoised groups
  """
  # Select denoising function
  if denoise_method == 'non_overlap':
    denoise_func = denoise_jaccard.denoise_alerts_non_overlap
  elif denoise_method == '50overlap':
    denoise_func = denoise_jaccard.denoise_alerts_50overlap
  elif denoise_method == '75overlap':
    denoise_func = denoise_jaccard.denoise_alerts_75overlap
  else:
    print(f'Unknown denoise_method: {denoise_method}. Skipping denoising.')
    return delta_dict
  
  # Apply denoising for each delta
  for delta, groups in delta_dict.items():
    # Flatten groups to alerts and timestamps
    all_alerts = []
    all_timestamps = []
    for group in groups:
      all_alerts.extend(group.alerts)
    
    # Extract timestamps from alerts
    for alert in all_alerts:
      try:
        if 'timestamp' in alert.d:
          all_timestamps.append(parser.parse(alert.d['timestamp']).timestamp())
        elif '@timestamp' in alert.d:
          all_timestamps.append(parser.isoparse(alert.d['@timestamp']).timestamp())
        else:
          all_timestamps.append(0)
      except:
        all_timestamps.append(0)
    
    # Apply denoising
    if len(all_alerts) > 0:
      filtered_alerts, filtered_timestamps, denoising_info = denoise_func(
        all_alerts, all_timestamps, denoise_window, denoise_threshold
      )
      
      num_removed = len(all_alerts) - len(filtered_alerts)
      if num_removed > 0:
        print(f'    [{denoise_method}] delta={delta}: removed {num_removed} alerts from {filegroup}')
      
      # Rebuild groups from filtered alerts
      filtered_group_times = time_delta_group.get_time_delta_group_times(filtered_timestamps, delta)
      filtered_groups = time_delta_group.get_groups(filtered_alerts, filtered_timestamps, filtered_group_times)
      
      # Update delta_dict with denoised groups
      delta_dict[delta] = filtered_groups
  
  return delta_dict
