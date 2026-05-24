# 1️⃣ PERIODIC_NOISE_DETECTION_README - TÓM TẮT

## 📌 Nội dung chính
Tài liệu hướng dẫn nhanh về phương pháp phát hiện và loại bỏ nhiễu định kỳ trong cảnh báo bảo mật bằng độ đo Jaccard.

## 🎯 Mục đích
Phát hiện và loại bỏ các cảnh báo lặp lại (periodic noise) trong hệ thống IDS. Ví dụ: cảnh báo OSSEC/Suricata spam lặp đi lặp lại ở những khoảng thời gian đều đặn.

## 🔑 Đặc điểm chính
- ✅ So sánh cảnh báo qua tất cả các cửa sổ thời gian (không chỉ liên tiếp)
- ✅ 3 chiến lược cửa sổ trượt: không overlap, 50% overlap, 75% overlap
- ✅ Tùy chỉnh ngưỡng Jaccard (mặc định: 0.8)
- ✅ Tích hợp liền mạch vào pipeline xử lý hiện tại

## 📂 File được tạo
- `preprocessing/denoise_jaccard.py` - Module chính (267 dòng)
- Config & hướng dẫn: DENOISING_CONFIG.md, INTEGRATION_GUIDE.md
- Script mẫu: samples/sample_denoise_jaccard.py, sample_denoise_test.py

## 🚀 Khởi động nhanh
1. Chạy test: `python samples/sample_denoise_test.py`
2. Kết quả mong đợi:
   - Non-overlap: 0% loại bỏ (tốc độ nhanh, độ nhạy thấp)
   - 50% overlap: 8.5-10% loại bỏ (cân bằng)
   - 75% overlap: 11.2-15% loại bỏ (tỉ mỉ, chậm)

## 📊 Bảng so sánh 3 phương pháp

| Phương pháp | Kích cửa sổ | Bước | Overlap | Tốc độ | Độ nhạy |
|---|---|---|---|---|---|
| Non-overlap | 60s | 60s | 0% | ⚡ Nhanh | Thấp |
| 50% overlap | 60s | 30s | 50% | ⚡⚡ Trung bình | Trung bình |
| 75% overlap | 60s | 15s | 75% | ⚡⚡⚡ Chậm | Cao |

## 💡 Gợi ý
Khởi động với `non_overlap` để đạt hiệu suất. Chỉ sử dụng overlap cao nếu cần thiết.

## 📖 Tiếp theo
Đọc file #2 (METHODS_COMPARISON.md) để hiểu chi tiết về 3 phương pháp.
