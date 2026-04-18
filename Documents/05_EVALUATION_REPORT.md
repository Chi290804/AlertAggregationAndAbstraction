# 5️⃣ EVALUATION_REPORT - TÓM TẮT

## 📌 Nội dung chính
Báo cáo chi tiết kết quả đánh giá các phương pháp loại bỏ nhiễu trên dữ liệu OSSEC.

## 🎯 Mục đích
Trình bày kết quả thực nghiệm, giải thích các chỉ số đánh giá (metrics), và giúp hiểu cách sử dụng dữ liệu loại bỏ nhiễu.

## 📊 Kết quả nhanh (ossec_cup.json - 7926 cảnh báo)

| Phương pháp | Loại bỏ | % Loại bỏ | Cửa sổ |
|---|---|---|---|
| Không loại bỏ | 0 | 0.0% | 0 |
| Non-overlap | 0 | 0.0% | 42 |
| 50% overlap | 672 | 8.5% | 87 |
| 75% overlap | 887 | 11.2% | 174 |

**Phát hiện:** Dữ liệu có nhiễu định kỳ vừa phải. Phương pháp 50% và 75% overlap có thể loại bỏ 8.5-11.2%.

## 🔧 4 phương pháp được kiểm tra

### 1. None (Baseline)
- Không áp dụng loại bỏ nhiễu
- Dùng làm căn cứ so sánh
- Loại bỏ: 0%

### 2. Non-overlap
- Kích cửa sổ: 5 giây
- Bước: 5 giây (không overlap)
- Số cửa sổ: 42
- Loại bỏ: 0% (có thể cao hơn trên tập dữ liệu khác)
- Tốc độ: ⚡ Nhanh nhất

### 3. 50% Overlap
- Kích cửa sổ: 5 giây
- Bước: 2.5 giây (50% overlap)
- Số cửa sổ: 87
- Loại bỏ: 8.5% (672 cảnh báo)
- Tốc độ: ⚡⚡ Trung bình

### 4. 75% Overlap
- Kích cửa sổ: 5 giây
- Bước: 1.25 giây (75% overlap)
- Số cửa sổ: 174
- Loại bỏ: 11.2% (887 cảnh báo)
- Tốc độ: ⚡⚡⚡ Chậm nhất

## 🔍 Cách hoạt động

### Bước 1: Tạo cửa sổ
Chia cảnh báo thành các khoảng thời gian

### Bước 2: Chuyển đổi cảnh báo
Mỗi cảnh báo JSON → tập hợp các cặp `(khóa, giá trị)`

### Bước 3: Tính Jaccard Similarity
```
Jaccard(A, B) = |A ∩ B| / |A ∪ B|
```

### Bước 4: Loại bỏ cảnh báo
Nếu Jaccard ≥ 0.8 → Cảnh báo được đánh dấu loại bỏ

## 📈 Giải thích chỉ số

### Tỷ lệ loại bỏ
- **Thấp (< 5%)**: Dữ liệu có biến thiên hữu cơ
- **Vừa (5-20%)**: Phát hiện được một số many nhiễu định kỳ (💚 DATA NÀY)
- **Cao (20-50%)**: Có nhiều mẫu lặp
- **Rất cao (> 50%)**: Dữ liệu chủ yếu là lặp lại

### Số lượng cửa sổ
- Non-overlap: ≈ Khoảng thời gian / Kích cửa sổ
- 50% overlap: ≈ 2 × Non-overlap
- 75% overlap: ≈ 4 × Non-overlap

## 📖 Tiếp theo
Đọc file #6 (IMPLEMENTATION_SUMMARY.md) để hiểu chi tiết kỹ thuật.
