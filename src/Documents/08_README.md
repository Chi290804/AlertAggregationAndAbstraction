# 8️⃣ README - TÓM TẮT

## 📌 Nội dung chính
Tài liệu chính giải thích toàn bộ dự án aggregation cảnh báo từ các hệ thống IDS.

## 🎯 Nội dung chính

**Tên dự án:** aecid-alert-aggregation

**Mục đích:** Nhóm, phân cụm, và gộp cảnh báo bán cấu trúc từ nhiều hệ thống phát hiện xâm nhập (IDS).

**Từ nguồn:**
- [aminer](https://github.com/ait-aecid/logdata-anomaly-miner) - Log Data Anomaly Miner
- [Wazuh](https://wazuh.com/)

**Trên dataset:** [AIT-LDSv1.1](https://zenodo.org/record/4264796)

## 🚀 Khởi động nhanh

```bash
python3 aggregate.py
```

Kết quả đầu ra được lưu vào thư mục được chỉ định trong cấu hình.

## 📂 Cấu trúc Thư mục

```
├── preprocessing/     - Xử lý dữ liệu đầu vào
│   ├── label.py      - Gán nhãn cho nhóm
│   ├── objects.py    - Lớp Alert
│   ├── preprocess.py - Hàm xử lý trước
│   └── read_input.py - Đọc file (OSSEC, Aminer)
├── clustering/        - Nhóm cảnh báo theo thời gian
│   ├── objects.py    - Lớp Group
│   └── time_delta_group.py - Nhóm theo khoảng thời gian
├── similarity/        - Tính toán độ tương tự
│   └── similarity.py  - Các hàm tương tự
├── merging/          - Gộp nhóm thành meta-alert
│   ├── merge.py
│   └── objects.py
├── evaluation/       - Đánh giá kết quả
│   ├── evaluate.py
│   ├── cross_validation.py
│   └── ...
├── samples/          - Ví dụ sử dụng
└── data/             - Dữ liệu mẫu
    ├── aminer/       - AMINER datasets
    ├── ossec/        - OSSEC datasets
    └── sample/       - Sample data
```

## 📋 Luồng xử lý chính

1. **Đọc dữ liệu đầu vào** (read_input.py)
   - Đọc file OSSEC JSON hoặc AMINER TXT
   - Trích xuất cảnh báo và timestamps

2. **Nhóm cảnh báo theo thời gian** (time_delta_group.py)
   - Nhóm cảnh báo trong cửa sổ thời gian (delta)
   - Tạo các Group objects

3. **Gán nhãn tấn công** (label.py)
   - Gán nhãn loại tấn công cho mỗi nhóm

4. **Tính độ tương tự** (similarity.py)
   - So sánh các nhóm để tìm các mẫu
   - Tính Jaccard similarity

5. **Gộp thành meta-alerts** (merge.py)
   - Gộp các nhóm tương tự
   - Tạo meta-alert có ý nghĩa

6. **Đánh giá kết quả** (evaluation/)
   - Cross-validation
   - Tính chỉ số TPR, FPR, Precision, F1

## 📊 Ví dụ đầu ra

```
delta = 0.5: 125 groups
delta = 5: 19 groups

Processed group 1/125 from {'nmap'} with 2 alerts → Meta-alert 0
Processed group 2/125 from {'nmap'} with 2 alerts → Meta-alert 1
...

delta = 5: 15 meta-alerts generated

Meta-alerts stored in data/out/aggregate/meta_alerts.txt
Alerts stored in data/out/aggregate/alerts.txt
```

## ⚙️ Cấu hình

File: `aggregate_config.py`

**Các tham số chính:**
- `files` - Danh sách file đầu vào
- `deltas` - Các khoảng thời gian nhóm (giây)
- `input_type` - Loại dữ liệu input (aminer, ossec, wazuh)
- `group_strategy` - Chiến lược nhóm (delta, type, bayes)
- `denoise_enabled` - Bật loại bỏ nhiễu
- `denoise_method` - Phương pháp loại bỏ nhiễu

## 📊 3 Mức so sánh

1. **Alert-to-Alert** - So sánh 2 cảnh báo
2. **Group-to-Group** - So sánh 2 nhóm
3. **Group-to-MetaAlert** - So sánh nhóm với meta-alert

## 🔄 Các chiến lược nhóm

- `delta` - Nhóm theo khoảng thời gian
- `type` - Nhóm theo loại tấn công
- `bayes` - Nhóm bằng Naive Bayes

## 📖 Các file tài liệu bổ sung

- PERIODIC_NOISE_DETECTION_README.md - Hướng dẫn loại bỏ nhiễu
- METHODS_COMPARISON.md - So sánh phương pháp
- DENOISING_CONFIG.md - Cấu hình loại bỏ nhiễu
- INTEGRATION_GUIDE.md - Hướng dẫn tích hợp
- EVALUATION_REPORT.md - Báo cáo đánh giá

## 📖 Tiếp theo
Đọc file #9 (READING_ORDER.md) để xem hướng dẫn đọc.
