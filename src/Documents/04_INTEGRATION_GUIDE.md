# 4️⃣ INTEGRATION_GUIDE - TÓM TẮT

## 📌 Nội dung chính
Hướng dẫn từng bước để tích hợp module loại bỏ nhiễu Jaccard vào pipeline xử lý hiện tại.

## 🎯 3 bước chính

### Bước 1: Cập nhật aggregate_config.py

Thêm 4 dòng cấu hình:
```python
denoise_enabled = True
denoise_jaccard_threshold = 0.8
denoise_method = 'non_overlap'  # hoặc '50overlap', '75overlap'
denoise_window_size = 60  # giây (hoặc None)
```

### Bước 2: Sửa preprocessing/read_input.py

1. **Thêm import:**
```python
from preprocessing import denoise_jaccard
```

2. **Cập nhật chữ ký hàm:**
```python
def read_input(files, deltas, input_type, noise=0.0, 
               group_strategy='delta', group_type=[],
               denoise_enabled=False,
               denoise_method='non_overlap', 
               denoise_window_size=None, 
               denoise_jaccard_threshold=0.8):
```

3. **Thêm gọi hàm loại bỏ nhiễu** (sau khi đọc cảnh báo, trước nhóm theo thời gian):
```python
if denoise_enabled and len(alerts) > 0:
    window_size = denoise_window_size if denoise_window_size else min(deltas)
    print(f'Áp dụng loại bỏ nhiễu: {denoise_method}')
    
    if denoise_method == 'non_overlap':
        alerts, timestamps, info = denoise_jaccard.denoise_alerts_non_overlap(...)
    elif denoise_method == '50overlap':
        alerts, timestamps, info = denoise_jaccard.denoise_alerts_50overlap(...)
    elif denoise_method == '75overlap':
        alerts, timestamps, info = denoise_jaccard.denoise_alerts_75overlap(...)
    
    print(f'Loại bỏ {info["num_noise_alerts"]} cảnh báo')
```

### Bước 3: Cập nhật aggregate.py

Sửa dòng gọi `read_input()`:
```python
groups_dict = read_input.read_input(
    aggregate_config.files, 
    aggregate_config.deltas, 
    aggregate_config.input_type, 
    0.0,
    aggregate_config.group_strategy, 
    aggregate_config.group_type,
    aggregate_config.denoise_enabled,
    aggregate_config.denoise_method,
    aggregate_config.denoise_window_size,
    aggregate_config.denoise_jaccard_threshold
)
```

## 🔄 3 cách sử dụng

### Cách 1: Không loại bỏ nhiễu (mặc định)
```python
# Hoạt động như trước, không cần thay đổi
groups_dict = read_input.read_input(files, deltas, input_type, noise)
```

### Cách 2: Bật với cấu hình mặc định
```python
groups_dict = read_input.read_input(
    files, deltas, input_type, noise,
    enable_denoising=True  # Một dòng thay đổi!
)
```

### Cách 3: Cấu hình tùy chỉnh
```python
groups_dict = read_input.read_input(
    files, deltas, input_type, noise,
    enable_denoising=True,
    denoise_method='75overlap',
    denoise_window=5,
    denoise_threshold=0.8
)
```

## ✅ Tương thích ngược
- Mặc định: `denoise_enabled=False`
- Code cũ hoạt động không thay đổi
- Không ảnh hưởng đến `aggregate.py`, `noise_evaluate.py`

## 📖 Tiếp theo
Đọc file #5 (EVALUATION_REPORT.md) để xem kết quả đánh giá.
