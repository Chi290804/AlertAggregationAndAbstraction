from preprocessing import preprocess
from clustering import time_delta_group
from datetime import datetime
import random
import time
try:
  from preprocessing.denoise_jaccard import split_groups_by_cohesion
except Exception:
  split_groups_by_cohesion = None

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

def read_input(files, deltas, input_type, noise=0.0, group_strategy='delta', group_type=[]):
  # Giai đoạn A - Chuẩn bị đầu vào (Input loading)
  # Vai trò: Nạp alerts và timestamps từ các file trong `filegroup`;
  #         chuẩn hoá định dạng theo `input_type` (aminer/ossec/wazuh).
  # Kết quả: `alerts`, `timestamps` sẵn sàng cho các bước tiếp theo.
  t_start_read_input = time.perf_counter()
  print('[READ] Start read_input')
  groups_dict = {}
  for filegroup in files:
    t_start_file = time.perf_counter()
    print(f"[READ] Processing filegroup={filegroup}")
    alerts = []
    timestamps = []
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

    # Giai đoạn B - Tiêm nhiễu (tùy chọn)
    # Vai trò: Nếu tham số `noise` > 0 thì thêm các cảnh báo giả (noise) ngẫu nhiên
    #         vào danh sách `alerts` theo mật độ trung bình (alert / phút).
    if noise != 0.0:
      t_noise_start = time.perf_counter()
      # Noise specifies the average amount of injected false alarms per minute, measured from first to last occurring alert
      max_ts = max(timestamps)
      min_ts = min(timestamps)
      number_to_inject = (max_ts - min_ts) / 60.0 * noise
      sample_alerts = random.sample(alerts, min(100, len(alerts)))
      while number_to_inject > 0:
        number_to_inject -= 1
        new_alert = random.choice(sample_alerts).get_alert_clone()
        new_alert.noise = True
        alerts.append(new_alert)
        timestamps.append(random.uniform(min_ts, max_ts))
      t_noise_end = time.perf_counter()
      print(f"[READ] Noise injection time: {t_noise_end - t_noise_start:.3f}s, injected~={number_to_inject}")

    # build mapping alert -> timestamp to allow recomputing group time ranges after denoising
    try:
      alert_ts_map = {alerts[i]: timestamps[i] for i in range(len(alerts))}
    except Exception:
      alert_ts_map = None

    # Giai đoạn C - Gom nhóm theo thời gian (Delta grouping)
    # Vai trò: Với mỗi `delta` trong `deltas` sẽ tính các interval `group_times`
    #         rồi gán alert vào các `groups` tương ứng (time-window grouping).
    deltas.sort() # deltas have to be sorted for correct group subgroups and supergroup!
    delta_dict = {}
    prev_groups = None
    if group_strategy == 'delta':
      t_delta_start = time.perf_counter()
      for delta in deltas:
        t_delta_iter_start = time.perf_counter()
        # Tính thời gian nhóm (group_times) dựa trên khoảng cách delta
        group_times = time_delta_group.get_time_delta_group_times(timestamps, delta)
        groups = time_delta_group.get_groups(alerts, timestamps, group_times)

        # Giai đoạn D - Denoise theo độ cô đặc (Cohesion-based Denoising)
        # Vai trò: Ngay sau khi có `groups` cho mỗi `delta`, thực hiện tách nhóm
        #         dựa trên cohesion nội dung bằng `split_groups_by_cohesion` (nếu có).
        # Lý do: tránh "noise bridging" bởi các alert nhiễu xuất hiện ngẫu nhiên và
        #       làm cầu nối giữa các cuộc tấn công khác nhau khi gom theo thời gian.
        if split_groups_by_cohesion is not None:
          try:
            t_denoise_start = time.perf_counter()
            denoised_groups, noise_alerts = split_groups_by_cohesion(groups)
            t_denoise_end = time.perf_counter()
            print(f"[READ] Denoise for delta={delta} time: {t_denoise_end - t_denoise_start:.3f}s")
            groups = denoised_groups
            # Recompute group_times from alert timestamps so printing remains accurate
            if alert_ts_map is not None:
              recomputed_times = []
              for g in groups:
                try:
                  ts_vals = [alert_ts_map[a] for a in g.alerts]
                  recomputed_times.append((min(ts_vals), max(ts_vals)))
                except Exception:
                  recomputed_times.append((0, 0))
              group_times = recomputed_times
          except Exception as e:
            print(f"[DENOISE ERROR] delta={delta}: {e}")

        # Kết nối super/subgroups giữa các bước delta liên tiếp
        if prev_groups is None:
          prev_groups = groups # Initial pass, i.e., groups with smallest delta (denoised)
        else:
          time_delta_group.find_group_connections(prev_groups, groups)
          prev_groups = groups # Use group in next iteration when delta is one step larger
        t_delta_iter_end = time.perf_counter()
        print('delta = ' + str(delta) + ': ' + str(len(groups)) + ' groups in ' + str(filegroup))
        print(f"[READ] Delta iteration {delta} took {t_delta_iter_end - t_delta_iter_start:.3f}s")
        # Debugging output: Print each group interval with number of alerts per group
        #for group_time in group_times:
        #  print(str(group_time) + ': ' + str(len(groups[group_times.index(group_time)].alerts)))
        delta_dict[delta] = groups
        # Debug: detailed group listing with time ranges
        try:
          print(f"delta = {delta}: {len(groups)} groups in {filegroup}")
          print(f"--- [GROUPS] file={filegroup}, delta={delta}, total_groups={len(groups)}")
          for idx, (g, gt) in enumerate(zip(groups, group_times), start=1):
            gid = getattr(g, 'id', idx)
            cnt = len(getattr(g, 'alerts', []))
            start_ts, end_ts = gt
            try:
              start_str = datetime.fromtimestamp(start_ts).isoformat(sep=' ')
              end_str = datetime.fromtimestamp(end_ts).isoformat(sep=' ')
            except Exception:
              start_str = f"{start_ts:.2f}"
              end_str = f"{end_ts:.2f}"
            print(f"Group {idx} (id={gid}): {cnt} alerts, time from {start_str} to {end_str}")
        except Exception as e:
          print(f"--- [GROUPS] Error printing groups for file={filegroup}, delta={delta}: {e}")
      t_delta_end = time.perf_counter()
      print(f"[READ] All delta iterations took {t_delta_end - t_delta_start:.3f}s")
    elif group_strategy == 'type':
      # Giai đoạn E - Gom nhóm theo trường `type`
      # Vai trò: Phân loại alerts theo `group_type` (các đường dẫn trường trong JSON),
      #         sau đó áp dụng delta grouping riêng cho mỗi loại và cuối cùng fuse
      #         các nhóm gần nhau về thời gian.
      # First, split groups and group times by type.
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
        # Debug: detailed fused group listing with time ranges
        try:
          print(f"delta = {delta}: {len(fused_groups)} groups in {filegroup}")
          print(f"--- [GROUPS] file={filegroup}, delta={delta}, total_groups={len(fused_groups)}")
          for idx, (g, gt) in enumerate(zip(fused_groups, fused_times), start=1):
            gid = getattr(g, 'id', idx)
            cnt = len(getattr(g, 'alerts', []))
            start_ts, end_ts = gt
            try:
              start_str = datetime.fromtimestamp(start_ts).isoformat(sep=' ')
              end_str = datetime.fromtimestamp(end_ts).isoformat(sep=' ')
            except Exception:
              start_str = f"{start_ts:.2f}"
              end_str = f"{end_ts:.2f}"
            print(f"Group {idx} (id={gid}): {cnt} alerts, time from {start_str} to {end_str}")
        except Exception as e:
          print(f"--- [GROUPS] Error printing fused groups for file={filegroup}, delta={delta}: {e}")
    elif group_strategy == 'bayes':
      # Giai đoạn F - Gom nhóm theo Bayesian blocks
      # Vai trò: Sử dụng phương pháp bayesian blocks để phát hiện các khối thời gian
      #         (thời điểm có mật độ alerts khác thường) và tạo groups dựa trên đó.
      group_times = time_delta_group.get_time_bayes_group_times(timestamps)
      groups = time_delta_group.get_groups(alerts, timestamps, group_times)
      print(' * ' + str(len(groups)) + ' groups in ' + str(filegroup))
      delta_dict[-1] = groups
      # Debug: detailed bayes group listing with time ranges
      try:
        print(f"bayes grouping: {len(groups)} groups in {filegroup}")
        print(f"--- [GROUPS] file={filegroup}, bayes delta, total_groups={len(groups)}")
        for idx, (g, gt) in enumerate(zip(groups, group_times), start=1):
          gid = getattr(g, 'id', idx)
          cnt = len(getattr(g, 'alerts', []))
          start_ts, end_ts = gt
          try:
            start_str = datetime.fromtimestamp(start_ts).isoformat(sep=' ')
            end_str = datetime.fromtimestamp(end_ts).isoformat(sep=' ')
          except Exception:
            start_str = f"{start_ts:.2f}"
            end_str = f"{end_ts:.2f}"
          print(f"Group {idx} (id={gid}): {cnt} alerts, time from {start_str} to {end_str}")
      except Exception as e:
        print(f"--- [GROUPS] Error printing bayes groups for file={filegroup}: {e}")
    else:
      print('WARNING: Unknown group_strategy ' + str(group_strategy) + '. Aborting.')

    # Giai đoạn G - Ghi kết quả
    # Vai trò: Lưu `delta_dict` (đã được denoise theo cohesion ở bước D nếu có)
    #         vào `groups_dict` để các bước sau trong pipeline sử dụng.
    groups_dict[files.index(filegroup)] = delta_dict
  return groups_dict
