# 2️⃣ METHODS_COMPARISON - TÓM TẮT

## 📌 Nội dung chính
So sánh chi tiết 3 phương pháp cửa sổ trượt (sliding window) với sơ đồ ASCII, công thức toán học, và khi nào sử dụng từng phương pháp.

## 🎯 Mục đích
Giải thích cách hoạt động của 3 chiến lược:
1. **Non-overlap** (Stride = Kích cửa sổ)
2. **50% overlap** (Stride = Kích cửa sổ / 2)
3. **75% overlap** (Stride = Kích cửa sổ / 4)

## 🔍 Cơ chế hoạt động

### Bước 1: Tạo cửa sổ
```
Thời gian: 0s → 300s

Non-overlap:
  Cửa sổ 1: [0-60s] → 5 cảnh báo
  Cửa sổ 2: [60-120s] → 4 cảnh báo
  Cửa sổ 3: [120-180s] → 6 cảnh báo

50% overlap:
  Cửa sổ 1: [0-60s] → 5 cảnh báo
  Cửa sổ 2: [30-90s] → 7 cảnh báo
  Cửa sổ 3: [60-120s] → 4 cảnh báo

75% overlap:
  Cửa sổ 1: [0-60s] → 5 cảnh báo
  Cửa sổ 2: [15-75s] → 6 cảnh báo
  Cửa sổ 3: [30-90s] → 7 cảnh báo
```

### Bước 2: Chuyển đổi cảnh báo thành tập hợp
Mỗi JSON cảnh báo → tập hợp các cặp `(khóa, giá trị)`

### Bước 3: Tính Jaccard Similarity
```
Jaccard(A, B) = |A ∩ B| / |A ∪ B|
```
- A, B là hai cửa sổ
- Nếu Jaccard ≥ 0.8 → Cửa sổ có mẫu lặp → Đánh dấu loại bỏ

## 📊 So sánh chi tiết

| Phương pháp | Cửa sổ | So sánh | Coverage | Tốc độ | Khi nào dùng |
|---|---|---|---|---|---|
| Non-overlap | 5 | 10 cặp | Đầy đủ | ⚡ Nhanh | Tốc độ ưu tiên |
| 50% overlap | 10 | 45 cặp | Phát hiện biên | ⚡⚡ | Cân bằng |
| 75% overlap | 40 | 780 cặp | Cực kỳ kỹ | ⚡⚡⚡ | Độ chính xác tối đa |

## 📖 Tiếp theo
Đọc file #3 (DENOISING_CONFIG.md) để cấu hình tham số.
