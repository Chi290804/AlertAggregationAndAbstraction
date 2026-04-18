# 1️⃣2️⃣ COMPARE - TÓM TẮT

## 📌 Nội dung chính
Chi tiết 3 cấp độ so sánh cảnh báo được sử dụng trong dự án aggregation.

## 🎯 Mục đích
Giải thích các chiến lược so sánh cảnh báo từ cấp độ cơ bản (Alert-to-Alert) đến phức tạp (GroupToMetaAlert).

## 📋 3 Cấp Độ So Sánh

### 1️⃣ LEVEL 1: Alert-to-Alert Comparison

**Vị trí:** `similarity/similarity.py`

**Hàm chính:**
- `get_json_similarity(a, b, w=None)` - So sánh 2 cảnh báo JSON
- `get_dict_similarity(a, b, w=None)` - So sánh dictionary

**Áp dụng cho:** Alert objects (`preprocessing/objects.py`)

**5 Chiến lược So Sánh:**

#### A. Exact Value Matching
```python
if a[key] == b[key]:
    match += 1
else:
    mismatch += 1
```
**Cho:** Giá trị đơn giản (strings, numbers)

#### B. Wildcard Matching
```python
if a[key] là Wildcard hoặc b[key] là Wildcard:
    match += 1
```
**Cho:** Giá trị không xác định

#### C. Dictionary Nested Matching
```python
if cả a[key] và b[key] đều là dict:
    gọi recursively get_dict_similarity()
```
**Ví dụ:**
```python
alert_a = {'rule': {'id': '100', 'name': 'attack'}}
alert_b = {'rule': {'id': '100', 'name': 'attack'}}
# → Kết quả: match
```

#### D. List Similarity Matching
```python
match = số phần tử chung
mismatch = số phần tử khác nhau
similarity = match / (match + mismatch)
```
**Ví dụ:**
```python
a = ['nmap', 'nikto', 'upload']
b = ['nmap', 'nikto', 'exploit']
# match = 2, mismatch = 2
# Kết quả: 2/4 = 0.5
```

#### E. Mergelist Similarity
```python
match = số phần tử chung
mismatch = 0 nếu match > 0
similarity = match / min(len(a), len(b))
```

### 2️⃣ LEVEL 2: Group-to-Group Comparison

**Vị trí:** `clustering/objects.py`

**Hàm chính:**
- `compare_groups(group1, group2, weights)`

**Áp dụng cho:** Group objects (nhóm cảnh báo)

**Cách hoạt động:**
1. Trích xuất các alert từ nhóm 1 & 2
2. So sánh từng cặp alert
3. Tính độ tương tự trung bình

### 3️⃣ LEVEL 3: Group-to-MetaAlert Comparison

**Vị trí:** `merging/merge.py`

**Hàm chính:**
- `compare_group_to_meta_alert(group, meta_alert)`

**Áp dụng cho:** Gộp Group thành MetaAlert

**Cách hoạt động:**
1. So sánh group với tất cả alerts trong meta_alert
2. Nếu độ tương tự ≥ threshold → Thêm vào meta_alert
3. Nếu không → Tạo meta_alert mới

## 🔑 Khái Niệm Chính

### Wildcard
Đại diện cho giá trị không xác định hoặc quá đa dạng.

**Ví dụ:**
```python
alert = {
    'srcIP': '192.168.*',  # Wildcard IP
    'dstPort': '*'         # Wildcard port
}
```

### Weights
Những giá trị trọng số (tuỳ chọn) để điều chỉnh mức độ tầm quan trọng của từng trường.

### Similarity Score
Thang 0-1 biểu thị mức độ giống nhau:
- 0.0 = Hoàn toàn khác
- 0.5 = Nửa giống
- 1.0 = Giống hệt nhau

## 📊 Ví dụ Thực Tế

### Ví dụ 1: So sánh 2 Cảnh báo

```
Alert A:
{
  'rule_id': 2221030,
  'srcIP': '192.168.10.238',
  'attack_type': 'nmap'
}

Alert B:
{
  'rule_id': 2221030,
  'srcIP': '192.168.10.238',
  'attack_type': 'nmap'
}

Kết quả: Similarity = 1.0 (giống hệt)
```

### Ví dụ 2: So sánh nhóm

```
Group 1: [Alert A, Alert B, Alert C]
Group 2: [Alert A, Alert B, Alert D]

Số alert chung: 2
Tương tự trung bình: ~0.85
```

## 🔧 Tùy Chỉnh So Sánh

**File:** `aggregate_config.py`

```python
# Cấu hình so sánh
similarity_weights = {
    'rule_id': 1.0,
    'srcIP': 0.8,
    'dstIP': 0.7,
    'attack_type': 0.9
}

# Ngưỡng tương tự
similarity_threshold = 0.7
```

## 📈 Độ Phức Tạp

```
Alert-to-Alert:    O(n) - n = số trường
Group-to-Group:    O(m²) - m = số alerts/group
Group-to-MetaAlert: O(m×k) - k = số alerts/meta-alert
```

## 💡 Best Practices

1. **Chọn ngưỡng phù hợp:** 0.6-0.8 thường được khuyên dùng
2. **Cân nhắc weights:** Trường quan trọng hơn nên có weight cao
3. **Xử lý wildcards:** Lựa chọn phục vụ trường hợp sử dụng

## 📖 Tóm Tắt
Dự án sử dụng 3 cấp độ so sánh phức tạp dần, cho phép gộp cảnh báo thành meta-alerts có ý nghĩa tại các cấp độ chi tiết khác nhau.
