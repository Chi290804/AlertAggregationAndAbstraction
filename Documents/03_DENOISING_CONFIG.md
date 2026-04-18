# 3️⃣ DENOISING_CONFIG - TÓM TẮT

## 📌 Nội dung chính
Hướng dẫn cấu hình tham số loại bỏ nhiễu để thêm vào file aggregate_config.py.

## ⚙️ 4 Tham số chính

| Tham số | Giá trị mặc định | Phạm vi | Ý nghĩa |
|---|---|---|---|
| `denoise_enabled` | True | True/False | Bật/tắt loại bỏ nhiễu |
| `denoise_jaccard_threshold` | 0.8 | 0.0-1.0 | Ngưỡng Jaccard (cao = nghiêm khắc) |
| `denoise_method` | 'non_overlap' | 'non_overlap', '50overlap', '75overlap', 'all' | Phương pháp sử dụng |
| `denoise_window_size` | None | Số (giây) | Kích cửa sổ (None = auto dùng min delta) |

## 📝 Ví dụ thêm vào aggregate_config.py

```python
# Cấu hình loại bỏ nhiễu
denoise_enabled = True
denoise_jaccard_threshold = 0.8
denoise_method = 'non_overlap'  # hoặc '50overlap', '75overlap'
denoise_window_size = 60  # giây (hoặc None để tự động)
```

## 📋 Các trường hợp sử dụng

### 1. Loại bỏ tối đa
```python
denoise_method = '75overlap'
denoise_threshold = 0.8
```
→ Loại bỏ 10-15% cảnh báo, chậm nhất

### 2. Cân bằng (KHUYÊN DÙNG)
```python
denoise_method = '50overlap'
denoise_threshold = 0.8
```
→ Loại bỏ 8-10% cảnh báo, tốc độ trung bình

### 3. Tác động tối thiểu
```python
denoise_method = 'non_overlap'
denoise_threshold = 0.8
```
→ Loại bỏ 0-5% cảnh báo, nhanh nhất

## 🔗 Tích hợp vào read_input.py

Thêm 4 tham số vào hàm `read_input()`:
- `denoise_enabled=False` → Mặc định tắt
- `denoise_method='non_overlap'` → Phương pháp
- `denoise_window_size=None` → Kích cửa sổ
- `denoise_jaccard_threshold=0.8` → Ngưỡng

## 📖 Tiếp theo
Đọc file #4 (INTEGRATION_GUIDE.md) để thực hiện tích hợp.
