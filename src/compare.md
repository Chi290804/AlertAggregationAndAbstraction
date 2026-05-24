# 🔍 Chi Tiết Các Chiến Lược So Sánh (Comparison Strategies)

## 📌 Tổng Quan

Dự án sử dụng **3 cấp độ so sánh** chính:
1. **Alert-to-Alert Comparison** (So sánh giữa 2 cảnh báo)
2. **Group-to-Group Comparison** (So sánh giữa 2 nhóm cảnh báo)
3. **Group-to-MetaAlert Comparison** (So sánh nhóm với meta-alert)

Mỗi cấp độ có những chiến lược khác nhau tùy thuộc vào loại dữ liệu.

---

## 🎯 Level 1: Alert-to-Alert Comparison

### **Vị Trí**: `similarity/similarity.py`

### **Hàm Chính**:
- `get_json_similarity(a, b, w=None)` - So sánh 2 cảnh báo (JSON objects)
- `get_dict_similarity(a, b, w=None)` - Hàm recursive để so sánh dictionary

### **Đối Tượng Áp Dụng**:
- `Alert` objects (được định nghĩa trong `preprocessing/objects.py`)
- So sánh từng field (key-value pair) của cảnh báo

### **Chiến Lược So Sánh**:

#### **A. Exact Value Matching**
```
Nếu a[key] == b[key]:
  → match += 1
Ngược lại:
  → mismatch += 1
```
**Áp dụng**: Các giá trị đơn giản (strings, numbers, booleans)

#### **B. Wildcard Matching**
```
Nếu a[key] là Wildcard hoặc b[key] là Wildcard:
  → match += 1 (wildcard khớp với bất cứ gì)
```
**File**: `merging/objects.py`
**Mục đích**: Đại diện cho giá trị không xác định hoặc quá đa dạng

#### **C. Dictionary Nested Matching**
```
Nếu cả a[key] và b[key] đều là dict:
  → Gọi recursively get_dict_similarity()
  → So sánh từng nested field
```
**Ví dụ**:
```python
alert_a = {'rule': {'id': '100', 'name': 'attack'}}
alert_b = {'rule': {'id': '100', 'name': 'attack'}}
# → Kết quả: match (khớp hoàn toàn)
```

#### **D. List Similarity Matching**
```
Hàm: get_list_similarity(a, b)
  match = số phần tử chung
  mismatch = số phần tử khác nhau
  similarity = match / (match + mismatch)
```
**Ví dụ**:
```python
a = ['nmap', 'nikto', 'upload']
b = ['nmap', 'nikto', 'exploit']
# Phần tử chung: 'nmap', 'nikto' → match = 2
# Phần tử khác: 'upload', 'exploit' → mismatch = 2
# Kết quả: 2/(2+2) = 0.5
```

#### **E. Mergelist Similarity**
```
Hàm: get_mergelist_similarity(merge_a, merge_b)
  match = số phần tử chung trong 2 mergelists
  mismatch = 0 nếu match > 0, ngược lại = 1
  similarity = match / min(len(merge_a), len(merge_b))
```
**Mục đích**: So sánh 2 tập hợp giá trị (mergelist)
**Ví dụ**:
```python
merge_a = Mergelist(['192.168.1.1', '192.168.1.2', '192.168.1.3'])
merge_b = Mergelist(['192.168.1.2', '192.168.1.3', '192.168.1.4'])
# Chung: 2 phần tử → match = 2
# Kết quả: 2 / min(3, 3) = 0.667
```

#### **F. Alert-Mergelist Matching**
```
Hàm: get_alert_mergelist_similarity(a, merge, a_type)
  match = nếu giá trị a tồn tại trong merge.elements
  mismatch = nếu a là list, kiểm tra từng element
```
**Mục đích**: So sánh giá trị đơn với tập hợp giá trị
**Ví dụ**:
```python
a = '192.168.1.1'
merge = Mergelist(['192.168.1.1', '192.168.1.2', '192.168.1.3'])
# Kết quả: match = 1 (tồn tại trong merge)
```

#### **G. Missing Key Handling**
```
Nếu key tồn tại trong a nhưng không trong b:
  → mismatch += 0.5 + weight(a[key])
  
weight() = 1 + log(size) nếu là list/dict, ngược lại = 1
```
**Mục đích**: Xử lý các trường bị thiếu
**Ví dụ**:
```python
a = {'src_ip': '192.168.1.1', 'port': 80}
b = {'src_ip': '192.168.1.1'}  # Thiếu 'port'
# mismatch += 0.5 + weight('80') = 0.5 + 1 = 1.5
```

### **Công Thức Cuối Cùng**:
```
similarity = match / (match + mismatch)
Giá trị: [0, 1]
  - 0.0: hoàn toàn khác nhau
  - 1.0: giống hệt nhau
```

### **Trọng Số (Weights Parameter - w)**:
```python
# Từ aggregate_config.py
w = {
  'timestamp': 0,      # Bỏ qua timestamp (thay đổi liên tục)
  'Timestamp': 0,
  'timestamps': 0,
  'Timestamps': 0
}
# Các field khác sẽ nhân với 1 (trọng số mặc định)
```

---

## 🎯 Level 2: Group-to-Group Comparison

### **Vị Trị**: `similarity/similarity.py`

### **Đối Tượng Áp Dụng**:
- `Group` objects (được định nghĩa trong `clustering/objects.py`)
- So sánh 2 nhóm cảnh báo tính toán từ `find_alert_matching()` trước

### **Hàm Chính**:
```python
def get_group_similarity(group_a, group_b, 
                        early_stopping_threshold=0.0,
                        w=None,
                        min_alert_match_similarity=0.0,
                        alignment_weight=0.0,
                        strategy='best',        # ← Chiến lược
                        partial=False)
```

### **3 Chiến Lược Chính**:

---

### **A. Strategy: 'best' (Exact Matching)**

**Mô Tả**: So sánh tất cả các cặp alert từ 2 group, tìm matching tốt nhất

**Hàm**: `get_group_similarity_exact()`

**Thuật Toán**:
```
1. Gọi find_alert_matching() để tìm cặp alert tương tự nhất
2. Mỗi alert trong group_a khớp với ≤1 alert trong group_b
3. Tính average similarity của các cặp alert được matched
4. Normalize bằng max(len(group_a.alerts), len(group_b.alerts))
```

**Early Stopping**:
```python
if current_max_dist > max_allowed_total_dist:
    return {}  # Dừng tìm kiếm sớm nếu không thể đạt threshold
```

**Alignment Weight (để xem thứ tự alert)**:
```python
if alignment_weight != 0.0:
    # Sử dụng editdistance.eval() để so sánh thứ tự các index
    alignment_distance = editdistance.eval(alignment_a, alignment_b)
    s = s * (1 - alignment_weight) + (alignment_distance / max_len) * alignment_weight
```

**Formula**:
```
similarity = (Σ similarity_matched_pairs) / max(len_group_a, len_group_b)
Được điều chỉnh bởi alignment_weight để tính thứ tự
```

**Khi Sử Dụng**: Khi số lượng alert không quá lớn (< 2000 alerts)

**Ví Dụ**:
```
Group A: [alert_1, alert_2, alert_3]
Group B: [alert_1', alert_2', alert_3']

Matching:
  alert_1 ↔ alert_1' (similarity = 0.9)
  alert_2 ↔ alert_2' (similarity = 0.8)
  alert_3 ↔ alert_3' (similarity = 0.7)

Kết quả: (0.9 + 0.8 + 0.7) / 3 = 0.8
```

---

### **B. Strategy: 'bag' (Bag-of-Words Matching)**

**Mô Tả**: So sánh dựa trên "bag" (tập hợp đại diện) của mỗi group

**File**: `clustering/objects.py` → `create_bag_of_alerts()`

**Số Tính Toán Trước**:
```python
# Mỗi Group có bag_of_alerts: {merged_alert: frequency}
group.bag_of_alerts = {
    merged_alert_1: 5,      # Xuất hiện 5 lần
    merged_alert_2: 3,      # Xuất hiện 3 lần
    merged_alert_3: 2       # Xuất hiện 2 lần
}
```

**Cách Tính Bag**:
```python
# Từ create_bag_of_alerts()
Với mỗi alert trong group:
  1. Tìm bag_alert tương tự nhất từ alerts_to_merge dict
  2. Nếu similarity >= threshold → Thêm vào group của bag_alert đó
  3. Ngược lại → Tạo bag_alert mới
  4. Gộp alerts_to_merge_list bằng merge_json()
```

**Hàm So Sánh**: `get_group_similarity_bag()`

**Thuật Toán**:
```
1. Lấy keys từ group_a.bag_of_alerts và group_b.bag_of_alerts
2. Tìm cặp bag_alert tương tự nhất (alert matching)
3. Với mỗi cặp matched:
   - Nếu cả 2 có tuple (interval): Kiểm tra overlap
   - Nếu 1 là tuple, 1 là số: Kiểm tra số nằm trong interval
   - Nếu cả 2 là số: Tính tỉ lệ min/max
4. Tính average: s / max(len_bag_a, len_bag_b)
```

**Công Thức Overlap Interval**:
```
Nếu min(b1, b2) >= max(a1, a2):  # Có overlap
  → similarity += 1
Ngược lại:  # Không overlap
  → similarity += ratio của các khoảng
```

**Khi Sử Dụng**: 
- Khi số lượng alert rất lớn (> 2000)
- Để tiết kiệm tính toán

**Ví Dụ**:
```
Group A bag:
  merged_alert_1 (nmap): 10
  merged_alert_2 (nikto): 5

Group B bag:
  merged_alert_1' (nmap): 8
  merged_alert_2' (exploit): 3

Matching: merged_alert_1 ↔ merged_alert_1'
  min(10, 8) / max(10, 8) = 8/10 = 0.8
  
Kết quả: 0.8 / 2 = 0.4 (vì chỉ có 1 cặp match)
```

---

### **C. Strategy: 'avg' (Average Matching)**

**Mô Tả**: Tính average similarity của TẤT CẢ cặp alert

**Hàm**: `get_group_similarity_avg()`

**Thuật Toán**:
```
1. So sánh từng cặp (a, b) từ group_a và group_b
2. Tính average: Σ similarity / (len_a * len_b)
```

**Công Thức**:
```
similarity = Σ(similarity(a, b) for a in group_a, b in group_b) 
             / (len(group_a) * len(group_b))
```

**Khi Sử Dụng**: Hiếm (chỉ khi chỉ định strategy='avg')

**Ví Dụ**:
```
Group A: [alert_1, alert_2]
Group B: [alert_1', alert_2']

Tính toàn bộ 4 cặp:
  sim(alert_1, alert_1') = 0.9
  sim(alert_1, alert_2') = 0.3
  sim(alert_2, alert_1') = 0.4
  sim(alert_2, alert_2') = 0.8

Kết quả: (0.9 + 0.3 + 0.4 + 0.8) / 4 = 0.6
```

---

### **D. Strategy: 'bag' + Alignment (Kết Hợp)**

**Mô Tả**: Kết hợp bag-of-words với sequence alignment (so sánh thứ tự)

**Hàm Bổ Sung**: `get_group_similarity_alignment()`

**Công Thức Kết Hợp** (khi alignment_weight != 0):
```
s_final = s_bag * (1 - alignment_weight) 
        + s_alignment * alignment_weight

Với alignment_weight ∈ [0, 1]
  - 0: chỉ dùng bag similarity
  - 1: chỉ dùng alignment similarity
  - 0.1: 90% bag, 10% alignment (default từ config)
```

**Alignment Algorithm**:
```
1. Tạo alignment sequences từ merge_seq của mỗi group
2. Sử dụng CSequenceMatcher() để tính Longest Common Subsequence (LCS)
3. Tính alignment similarity = lcs_length / min(len_a, len_b)
```

**File**: `similarity/similarity.py` sử dụng `cdifflib.CSequenceMatcher`

**Khi Sử Dụng**: Khi muốn xem xét thứ tự của các cảnh báo trong group

---

### **Summary: Khi Nào Dùng Chiến Lược Nào**

| Strategy | Size | Tính Toán | Thứ Tự | Khi Dùng |
|----------|------|-----------|--------|----------|
| **best** | < 2000 | Cao | Có | Precision cao, để tìm exact matches |
| **bag** | > 2000 | Thấp | Không | Performance, khi data lớn |
| **avg** | Bất kỳ | Cao | Không | Hiếm, test nguyên mẫu |
| **bag+alignment** | > 2000 | Trung bình | Có | Balance giữa performance và precision |

---

## 🎯 Evaluation Scripts - Chiến Lược Nào Được Sử Dụng?

### **Tất Cả Evaluation Scripts Sử Dụng: DYNAMIC STRATEGY SELECTION**

Tất cả các evaluation scripts đều **không chỉ định strategy cố định**, thay vào đó sử dụng **dynamic (động) lựa chọn** dựa trên kích thước dữ liệu (parameter `bag_limit=2000`).

#### **1. evaluate.py** 📊
**Vị trí**: Trực tiếp đánh giá aggregation

**Cấu hình**:
```python
bag_limit = 2000  # Mặc định (không hiển thị)
alignment_weight = 0.1
```

**Cách Dùng**:
```python
mam.add_to_meta_alerts(group, delta, threshold, 
                       min_alert_match_similarity=...,
                       w=w, 
                       alignment_weight=0.1)
                       # Không chỉ định strategy
```

**Kết Quả**: 
- Strategy được lựa chọn **tự động** trong `get_most_similar_meta_alert()`:
  - Nếu `len(group.alerts) × len(meta_alert.alerts) > 2000` → **'bag'**
  - Ngược lại → **'best'**
- Áp dụng alignment weight: **0.1** (90% bag/best, 10% alignment)

**Mục Đích**: Đánh giá toàn bộ quy trình với các tham số khác nhau (delta, threshold)

---

#### **2. cross_validation.py** 🔄
**Vị trí**: Leave-one-out cross validation

**Cấu hình**:
```python
bag_limit = 2000  # Mặc định
alignment_weight = 0.1
partial = False
```

**Cách Dùng**:
```python
meta_alert, similarity = mam.get_most_similar_meta_alert(
    group, delta, threshold, 
    bag_limit=2000,          # ← Điểm chính
    w=w, 
    alignment_weight=0.1,
    partial=False)
```

**Kết Quả**:
- **Dynamic strategy**: 'best' hoặc 'bag' dựa trên kích thước
- Sử dụng **partial=False** → Symmetric similarity

**Mục Đích**: Huấn luyện trên 3 file, test trên 1 file (repeat 4 lần)

---

#### **3. hierarchical_clustering.py** 🌳
**Vị trí**: Hierarchical clustering phục vụ visualization

**Cấu hỉnh**:
```python
alignment_weight = 0.1
min_alert_match_similarity_val = 0.3
```

**Cách Dùng**:
```python
code = kb.hierarchical_clustering(
    labels=labels, 
    min_alert_match_similarity=0.3,
    alignment_weight=0.1,
    bag_limit=2000)  # ← Mặc định
```

**Kết Quả**:
- **Dynamic strategy** (sẽ được gọi trong hierarchical_clustering)
- Không có explicit strategy chỉ định

**Mục Đích**: Tạo dendrogram (R script) để visualize cấu trúc groups

---

#### **4. mds.py** 🎯 (EXPLICIT STRATEGY SELECTION)
**Vị trí**: Multi-Dimensional Scaling - TỰ CHỌN STRATEGY RÕ RÀNG

**Cấu hỡng**:
```python
bag_limit = 2000
alignment_weight = 0.1
```

**Cách Dùng - HAS EXPLICIT STRATEGY SELECTION**:
```python
for group in group_list:
    for group_inner in group_list:
        if len(group.alerts) * len(group_inner.alerts) > bag_limit:
            # ✅ Explicit 'bag' strategy
            s = similarity.get_group_similarity(
                group, group_inner, 
                strategy='bag',              # ← RÕ RÀNG!
                w=w, 
                alignment_weight=0.1)
        else:
            # ✅ Explicit 'best' strategy
            s = similarity.get_group_similarity(
                group, group_inner, 
                strategy='best',             # ← RÕ RÀNG!
                w=w, 
                alignment_weight=0.1)
```

**Kết Quả**:
- **IF** `len_group_a × len_group_b > 2000` → **'bag' + alignment (0.1)**
- **ELSE** → **'best' + alignment (0.1)**

**Mục Đích**: Tạo similarity matrix để input cho R/Python MDS visualization

---

#### **5. noise_evaluate.py** 🔊
**Vị trí**: Đánh giá robustness với noise/false alarms

**Cấu hỡng**:
```python
bag_limit = 2000
alignment_weight = 0.1
noises = [0.0, 0.01, 0.05, 0.1, 0.5, 1, 5, 10, 50, 100, 500]
```

**Cách Dùng**:
```python
mam.add_to_meta_alerts(
    group, delta, threshold, 
    min_alert_match_similarity=...,
    w=w, 
    alignment_weight=0.1)
    # Không chỉ định strategy → Dynamic
```

**Kết Quả**:
- **Dynamic strategy**: 'best' hoặc 'bag' dựa trên bag_limit
- Test với nhiều mức noise

**Mục Đích**: Đánh giá độ bền vững khi thêm false alarms

---

## 📊 Bảng So Sánh: Evaluation Scripts vs Strategy

| Script | File | Strategy | Ngưỡng Động | Alignment | Mục Đích |
|--------|------|----------|-------------|-----------|----------|
| **evaluate.py** | `evaluation/` | Dynamic | bag_limit=2000 | 0.1 | Unsupervised eval |
| **cross_validation.py** | `evaluation/` | Dynamic | bag_limit=2000 | 0.1 | Supervised eval (CV) |
| **hierarchical_clustering.py** | `evaluation/` | Dynamic | bag_limit=2000 | 0.1 | Dendrogram viz |
| **mds.py** | `evaluation/` | **EXPLICIT** | bag_limit=2000 | 0.1 | Similarity matrix |
| **noise_evaluate.py** | `evaluation/` | Dynamic | bag_limit=2000 | 0.1 | Robustness test |

---

## 🔑 Key Takeaways: Dynamic vs Explicit Strategy

### **Dynamic Strategy Selection** (Hiện Tại 4/5 Scripts)
```python
# Tự động lựa chọn trong get_most_similar_meta_alert()
if len(alerts_a) * len(alerts_b) > 2000:
    use_strategy = 'bag'    # Performance ưu tiên
else:
    use_strategy = 'best'   # Precision ưu tiên
```

**Ưu Điểm**:
- ✅ Tự động scale theo dữ liệu
- ✅ Cân bằng performance và precision
- ✅ Không cần sửa code nếu data lớn

**Nhược Điểm**:
- ❌ Khó dự báo strategy sẽ dùng
- ❌ Inconsistent khi dataset thay đổi

### **Explicit Strategy Selection** (mds.py)
```python
# Chỉ định rõ ràng strategy
if len(alerts_a) * len(alerts_b) > 2000:
    s = get_group_similarity(..., strategy='bag')
else:
    s = get_group_similarity(..., strategy='best')
```

**Ưu Điểm**:
- ✅ Rõ ràng, dễ debug
- ✅ Consistent behavior
- ✅ Có thể log strategy được dùng

**Nhược Điểm**:
- ❌ Code dài dòng
- ❌ Cần sửa nếu muốn thay đổi ngưỡng

---

## 💡 Khuyến Nghị: Khi Nào Sử Dụng Cái Gì?

### **Dùng Dynamic Strategy Khi**:
- ✅ Dataset size biến động
- ✅ Muốn tự động scale
- ✅ Production environment (tối ưu performance)

### **Dùng Explicit Strategy Khi**:
- ✅ Research/Analysis (cần kiểm soát)
- ✅ Benchmark/Comparison (cần consistency)
- ✅ Debug (cần transparency)
- ✅ Như mds.py làm

### **Recommendation**:
**mds.py là mẫu tốt nhất** vì:
1. Explicit strategy → Dễ hiểu
2. Có điều kiện rõ ràng
3. Dễ logging/debugging
4. Có thể so sánh 'best' vs 'bag'

---

## 🎓 Tóm Tắt Evaluation Strategies

```
aggregate.py (default):
  threshold=0.3, delta=[0.5,5]
  → Dynamic strategy selection
  → Bag-limit: 2000
  → Alignment: 0.1

evaluate.py:
  threshold=[0.2,0.3,0.4], delta=[0.5,5,50]
  → Dynamic (auto-select 'best' or 'bag')
  → Test multiple parameters

cross_validation.py:
  Leave-one-out CV, test classification accuracy
  → Dynamic strategy
  → Supervised training + testing

hierarchical_clustering.py:
  Generate dendrogram for visualization
  → Dynamic strategy
  → Single delta=10

mds.py (BEST PRACTICE):
  Create similarity matrix for MDS
  → EXPLICIT strategy selection
  → Custom threshold check per pair

noise_evaluate.py:
  Add synthetic false alarms
  → Test robustness
  → Dynamic strategy with varying noise levels
```

---

## 🎯 Level 3: Group-to-MetaAlert Comparison

### **Vị Trí**: `merging/objects.py` → `MetaAlertManager`

### **Đối Tượng Áp Dụng**:
- `Group` object (nhóm cảnh báo đến)
- `MetaAlert` object (meta-alert hiện tại)

### **Hàm Chính**:
```python
def get_most_similar_meta_alert(self, group, delta, threshold, 
                                min_alert_match_similarity=0.0,
                                max_val_limit=None,
                                min_key_occurrence=0.0,
                                min_val_occurrence=0.0,
                                bag_limit=2000,  # Ngưỡng chọn strategy
                                w=None,
                                alignment_weight=0.0,
                                force_label=None,
                                partial=False)
```

### **Quy Trình**:

```
1. Lấy tất cả meta-alerts cùng delta
2. Với mỗi meta-alert:
   
   a) Kiểm tra kích thước:
      if len(group.alerts) * len(meta_alert.alerts) > bag_limit:
          strategy = 'bag'      # Performance ưu tiên
      else:
          strategy = 'best'     # Precision ưu tiên
   
   b) Gọi get_group_similarity(group, 
                               meta_alert.alert_group,
                               strategy=strategy,
                               ...)
   
   c) Lưu similarity được tính
   
3. Trả về meta-alert có similarity cao nhất
4. Nếu similarity >= threshold:
   → Thêm group vào meta-alert đó
5. Ngược lại:
   → Tạo meta-alert mới
```

### **Early Exit**:
```python
if s == 1.0:  # Perfect match found
    break  # Không kiểm tra meta-alerts khác
```

### **Force Label** (optional):
```python
if force_label is None or meta_alert.alert_group.attacks == force_label:
    # Chỉ chọn meta-alert có label tấn công phù hợp
    maxSimilarity = s
```

---

## 📊 Ví Dụ Hoàn Chỉnh: Alert → Group → MetaAlert

```
=== STAGE 1: Alert-to-Alert ===
alert_1 = {
  'timestamp': 1000,
  'src_ip': '192.168.1.1',
  'rule': {'name': 'nmap_scan'}
}

alert_2 = {
  'timestamp': 1001,
  'src_ip': '192.168.1.1',
  'rule': {'name': 'nmap_scan'}
}

similarity = 0.95  (timestamp khác 1, nhưng được ignore vì w['timestamp']=0)

=== STAGE 2: Group Creation ===
Group_1 = [alert_1, alert_2]
bag_of_alerts = {
  merged_alert_nmap: 2
}
merge_seq = [merged_alert_nmap, merged_alert_nmap]

=== STAGE 3: Tính Bag ===
merged_alert_nmap = {
  'src_ip': ['192.168.1.1'],
  'rule.name': 'nmap_scan'
}

=== STAGE 4: Group-to-Group So Sánh ===
Group_1 (mới) vs Group_existing (đã lưu):

strategy = 'best' (vì số alerts < 2000)
→ find_alert_matching() tìm matching tốt nhất
→ Tính average similarity
→ Kết quả: 0.92

=== STAGE 5: Compare with MetaAlert ===
MetaAlert_nmap đã có alert_group với:
  bag_of_alerts: {merged_alert_nmap: 50}
  
similarity(Group_1, MetaAlert_nmap.alert_group) = 0.92
threshold = 0.3

0.92 >= 0.3? YES
→ Thêm Group_1 vào MetaAlert_nmap
→ Update alert_group bằng merge tất cả groups
```

---

## 🔧 Các Tham Số Điều Chỉnh

| Tham Số | Tác Dụng | Ảnh Hưởng |
|---------|---------|----------|
| **threshold** | Ngưỡng similarity để gộp | Cao → gộp ít, Thấp → gộp nhiều |
| **alignment_weight** | Tỷ lệ xem thứ tự cảnh báo | 0: không xem, 1: chỉ xem thứ tự |
| **w (weights)** | Trọng số cho từng field | Giảm trọng timestamp (w['timestamp']=0) |
| **min_alert_match_similarity** | Ngưỡng alert matching | Cao → strict matching |
| **bag_limit** | Ngưỡng chuyển strategy | Nếu alerts > 2000: dùng bag |
| **min_key_occurrence** | Min tần suất field | Lọc fields hiếm |
| **min_val_occurrence** | Min tần suất giá trị | Lọc values hiếm |

---

## 📁 File Reference Map

```
similarity/
├── similarity.py
│   ├── get_json_similarity() ................. Alert-to-Alert
│   ├── get_dict_similarity() ................ Nested comparison
│   ├── get_list_similarity() ............... List comparison
│   ├── get_mergelist_similarity() ........... Mergelist comparison
│   ├── find_alert_matching() ............... Alert pair matching
│   ├── get_group_similarity_exact() ........ Strategy: 'best'
│   ├── get_group_similarity_bag() .......... Strategy: 'bag'
│   ├── get_group_similarity_alignment() .... Sequence alignment
│   ├── get_group_similarity_avg() .......... Strategy: 'avg'
│   └── get_group_similarity() .............. Main dispatcher

preprocessing/
├── objects.py
│   └── class Alert .......................... Alert object

clustering/
├── objects.py
│   ├── class Group .......................... Group object
│   └── create_bag_of_alerts() .............. Bag computation

merging/
├── objects.py
│   ├── class MetaAlert ..................... MetaAlert object
│   ├── class MetaAlertManager .............. Manager for comparison
│   └── class Wildcard/Mergelist ............ Special value types
└── merge.py
    └── merge_json() ........................ Alert merging
```

---

## 🎓 Quick Reference: Khi So Sánh

### **Alert-to-Alert (JSON)**
```python
from similarity import similarity
sim = similarity.get_json_similarity(alert_a.d, alert_b.d, w=weights)
# Returns: float [0.0, 1.0]
```

### **Group-to-Group**
```python
sim = similarity.get_group_similarity(group_a, group_b, 
                                      strategy='best',
                                      alignment_weight=0.1)
# Returns: float [0.0, 1.0]
```

### **Group-to-MetaAlert**
```python
best_meta, similarity = mam.get_most_similar_meta_alert(
    group, delta=0.5, threshold=0.3, strategy='best')
# Returns: (MetaAlert or None, float)
```

---

## 🔬 Advanced: Partial Matching

**Tham Số**: `partial=True/False`

**Mục đích**: Xem nhóm A có được "bao gồm" trong nhóm B không?

**Khác Nhau**:
```
partial=False:  # Default
  similarity = matches / max(len_a, len_b)
  → Symmetric

partial=True:
  similarity = matches / len_a
  → Asymmetric: kiểm tra A ⊆ B?
```

**Ví Dụ**:
```
Group_A = [alert_1, alert_2]
Group_B = [alert_1, alert_2, alert_3, alert_4]

partial=False: 2/4 = 0.5
partial=True:  2/2 = 1.0  (A hoàn toàn nằm trong B)
```

---

---

## 🔴 Vấn Đề: Tại Sao TPR, FPR, F1 Score = 0 Khi Noise ≥ 50?

### **Hiện Tượng**:
Trong `noise_evaluate.py`, khi noise từ 50 trở lên:
- **TPR (True Positive Rate)** = 0
- **FPR (False Positive Rate)** = 0  
- **F1 Score** = 0

### **Nguyên Nhân Root Cause**:

#### **1️⃣ Cách Noise Được Tạo** (`read_input.py`)
```python
# Công thức: số noise alert = (max_ts - min_ts) / 60.0 * noise
# noise = 50 → ~50 false alert per minute

noises = [0.0, 0.01, 0.05, 0.1, 0.5, 1, 5, 10, 50, 100, 500]

# Mỗi noise alert là clone của alert thực
new_alert = random.choice(sample_alerts).get_alert_clone()
new_alert.noise = True  # ← Được đánh dấu
alerts.append(new_alert)
```

#### **2️⃣ Gán Nhãn Noise Group** (`label.py`)
```python
def label_group(group):
    only_noise_alerts = True
    for alert in group.alerts:
        if alert.noise is False:  # ← Kiểm tra flag
            only_noise_alerts = False
    
    if only_noise_alerts is True:
        attack = set(['noise'])  # ← Nhãn cho noise group
    elif len(attack) == 0:
        attack = set(['non-attack'])
    
    group.attacks = set(attack)
```

**Kết Quả**: 
- Noise group → label = `'noise'`
- Original attack group → label = `'nmap'`, `'nikto'`, etc.

#### **3️⃣ TRAINING Phase trong `noise_evaluate.py`**
```python
train_only_same_labels = True

for group in groups:
    label.label_group(group)  # Gán nhãn (có thể là 'noise')
    force_label = None
    if train_only_same_labels is True:
        force_label = group.attacks  # ← Chỉ train cùng label
    
    # QUAN TRỌNG: Chỉ có meta-alert với label = nmap, nikto, vrfy, ...
    # KHÔNG có meta-alert với label = 'noise'!
    mam.add_to_meta_alerts(group, delta, threshold, 
                          force_label=force_label, ...)
```

**Vấn Đề**: 
- Khi `train_only_same_labels=True` → Chỉ allow meta-alert tạo cho các group có attack label
- Noise group NOT included in training → **NO meta-alert for 'noise' label**
- Vậy trong meta_alerts dict, chỉ có meta-alert cho {nmap, nikto, vrfy, hydra, upload, exploit}

#### **4️⃣ TESTING Phase**
```python
meta_alert, similarity = mam.get_most_similar_meta_alert(group, delta, threshold, ...)

if similarity < min_group_match_similarity:  # min_group_match_similarity = 0.1
    meta_attacks = 'non-attack'
elif len(meta_alert.alert_group.attacks) > 1:
    meta_attacks = 'multiple'
else:
    meta_attacks = list(meta_alert.alert_group.attacks)[0]
```

**Điều Xảy Ra Khi Noise Cao (50+)**:
- Test set chứa **rất nhiều noise group**
- Mỗi noise group được so sánh với các meta-alert
- **Noise group KHÔNG khớp với bất kỳ meta-alert nào** (vì không có meta-alert 'noise')
- → `similarity` rất thấp (< 0.1)
- → Được đặt: `meta_attacks = 'non-attack'`

```
Predicted: group_attacks = 'noise', meta_attacks = 'non-attack'
→ MISMATCH! → FN++, FP++ (cho 'non-attack')
```

#### **5️⃣ Metrics Calculation**
```python
# Metrics cho label 'nmap'
if tp[delta][l] == 0 and fn[delta][l] == 0:
    tpr = 0
else:
    tpr = tp[delta][l] / (tp[delta][l] + fn[delta][l])
```

**Khi Noise >= 50:**

| Scenario | Kết Quả |
|----------|---------|
| **Original Labels** (nmap, nikto,...) | Được replace bởi 'noise' labels trong test |
| **TP** | 0 (không có test group từ nmap, nikto, ...) |
| **FN** | 0 (không có ground truth từ những label đó) |
| **TPR** | 0 / (0 + 0) = **0** ← Vô nghĩa! |
| **FPR** | 0 / (0 + tn) = **0** |
| **Precision** | 0 / (0 + fp) = **0** |
| **F1** | 0 / (0 + ...) = **0** |

### **Ví Dụ Cụ Thể**:

**Without Noise (noise=0):**
```
Test Groups:
- Group_1: 10 nmap alerts → similarity=0.95 → Đúng! TP++ ('nmap')
- Group_2: 8 nikto alerts → similarity=0.87 → Đúng! TP++ ('nikto')
- Group_3: 5 vrfy alerts → similarity=0.70 → Đúng! TP++ ('vrfy')

TP = 3, FN = 0, FP = 0
TPR = 3/(3+0) = 1.0 ✅
FPR = 0/(0+tn) = 0 ✅
F1 = 0.67+ ✅
```

**With Noise=50:**
```
Test Groups (Majority từ noise):
- Group_1: 5 original nmap + 45 noise alerts 
  → Gán nhãn: only_noise_alerts=False → label='nmap' ✓
  → similarity=0.05 (vì 45/50 là noise) → <0.1 → Đặt 'non-attack'
  → MỆT HỢPÏ! FN++ ('nmap'), FP++ ('non-attack')

- Group_2-100: Toàn noise alert 
  → label='noise' ✓
  → similarity=0.01 → <0.1 → Đặt 'non-attack'
  → ALL từ 'noise' → FN++ (nhưng không track 'noise' metrics)

TP ('nmap') = 0, FN ('nmap') = 1, etc.
TPR = 0/(0+1) = 0 ❌
FPR = 0/(fp+tn) = 0 ❌ (vì FP chỉ từ 'non-attack' prediction)
F1 = 0 ❌
```

### **Điểm Yếu của Design Này**:

| Vấn Đề | Ảnh Hưởng |
|--------|----------|
| **No meta-alert for noise** | Không có model để detect noise → mất khả năng differentiate |
| **similarity < 0.1 → 'non-attack'** | Mọi unmatched group → 'non-attack', nhầm lẫn label |
| **train_only_same_labels=True** | Không train model robustness cho noise scenario |
| **Metrics zero out** | Không thể đánh giá performance khi noise cao |

### **Giải Pháp Có Thể**:

1. **Train meta-alert cho 'noise' label**: Để model có thể detect noise
   ```python
   train_only_same_labels = False  # Allow noise meta-alert
   ```

2. **Tuning threshold động**: Thay đổi ngưỡng dựa trên dữ liệu
   ```python
   if noise > 10:
       min_group_match_similarity = 0.05  # Thấp hơn
   ```

3. **Fallback strategy**: Khi similarity rất thấp, cố gắng compare với 'noise' model
   ```python
   if similarity < threshold:
       try_noise_meta_alert()
   ```

4. **Separate noise model**: Training riêng mô hình cho noise detection

### **Kết Luận - Noise >= 50 Problem**:

```
Root Cause Chain:
1. Noise alert được tạo → 5-500 false alert per minute
2. Noise group được labels as 'noise'
3. Training bỏ qua noise group (supervised learning chỉ attack)
4. Testing: Noise group không khớp → similarity ~ 0
5. Metrics collapse vì: TP=0, FP=0 → TPR=0, FPR=0, F1=0
```

**Chịu trách nhiệm chính**: Thiết kế không xử lý noise trong training model
→ Không có defensive mechanism → Metrics không meaningful khi noise cao

---

## 🎯 Kết Luận

Dự án sử dụng **phương pháp multi-stage comparison**:

1. **Level 1 (Alert)**: Có 6 kiểu so sánh khác nhau (exact, wildcard, dict, list, mergelist, missing key)
2. **Level 2 (Group)**: Có 3 chiến lược chính (best, bag, avg) + alignment
3. **Level 3 (MetaAlert)**: Dynamic lựa chọn strategy dựa trên kích thước

**Điểm Mạnh**:
- ✅ Linh hoạt với dữ liệu đa dạng
- ✅ Tối ưu performance cho dữ liệu lớn
- ✅ Hỗ trợ weighted comparison
- ✅ Xử lý well-formed và poorly-formed alerts

**Điểm Yếu**:
- ❌ Phức tạp, khó tuning tham số
- ❌ Tính toán intensive cho 'best' strategy
- ❌ Không dễ dàng mở rộng thêm strategy mới
