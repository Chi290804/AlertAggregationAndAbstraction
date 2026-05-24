# aecid-alert-aggregation

## 📋 Giới thiệu Dự Án

Đây là một phương pháp toàn diện để **nhóm, phân cụm, và gộp cảnh báo bán cấu trúc** từ nhiều hệ thống phát hiện xâm nhập (IDS). Dự án này xử lý các cảnh báo từ [aminer](https://github.com/ait-aecid/logdata-anomaly-miner) (Log Data Anomaly Miner) và [Wazuh](https://wazuh.com/), được sử dụng để phân tích dataset [AIT-LDSv1.1](https://zenodo.org/record/4264796#.X7vQTFAxnmE).

**Mục tiêu chính**: Giảm lượng cảnh báo thô bằng cách gộp chúng thành các **meta-alert** có ý nghĩa hơn, giúp các nhân viên bảo mật phân tích nhanh hơn.

## 🚀 Hướng Dẫn Nhanh

Để chạy dự án với cấu hình mặc định:

```bash
python3 aggregate.py
```

Để tùy chỉnh cấu hình, sửa file `aggregate_config.py`. Kết quả đầu ra sẽ được lưu vào thư mục được chỉ định trong file cấu hình.

### Ví Dụ Kết Quả Output:

```
ubuntu@ubuntu:~/aecid-alert-aggregation$ python3 aggregate.py
delta = 0.5: 125 groups in ['data/ossec/ossec_cup.json', 'data/aminer/aminer_cup.txt']
delta = 5: 19 groups in ['data/ossec/ossec_cup.json', 'data/aminer/aminer_cup.txt']
delta = 0.5: 19 groups in ['data/ossec/ossec_onion.json', 'data/aminer/aminer_onion.txt']
delta = 5: 11 groups in ['data/ossec/ossec_onion.json', 'data/aminer/aminer_onion.txt']
delta = 0.5: 885 groups in ['data/ossec/ossec_insect.json', 'data/aminer/aminer_insect.txt']
delta = 5: 14 groups in ['data/ossec/ossec_insect.json', 'data/aminer/aminer_insect.txt']
delta = 0.5: 919 groups in ['data/ossec/ossec_spiral.json', 'data/aminer/aminer_spiral.txt']
delta = 5: 23 groups in ['data/ossec/ossec_spiral.json', 'data/aminer/aminer_spiral.txt']
Now processing file 1/4...
 Processing groups with delta = 0.5
  Processed group 1/125 from {'nmap'} phase with 2 alerts. New meta-alert 0 generated. (sim=-1.0)
  Processed group 2/125 from {'nmap'} phase with 2 alerts. New meta-alert 1 generated. (sim=0.0)
  Processed group 3/125 from {'nikto'} phase with 19603 alerts. New meta-alert 2 generated. (sim=0.0)
  Processed group 4/125 from {'vrfy'} phase with 2 alerts. New meta-alert 3 generated. (sim=0.0)
  Processed group 5/125 from {'vrfy'} phase with 38 alerts. New meta-alert 4 generated. (sim=0.0)
  Processed group 6/125 from {'vrfy'} phase with 100 alerts. Add group to meta-alert 4 (sim=0.44) representing {'vrfy'}
  Processed group 7/125 from {'vrfy'} phase with 80 alerts. Add group to meta-alert 4 (sim=1.0) representing {'vrfy'}
  Processed group 8/125 from {'vrfy'} phase with 80 alerts. Add group to meta-alert 4 (sim=1.0) representing {'vrfy'}
  ...

 Processing groups with delta = 5
  Processed group 1/23 from {'nmap'} phase with 4 alerts. Add group to meta-alert 22 (sim=0.6) representing {'nmap'}
  Processed group 2/23 from {'nikto'} phase with 6150 alerts. Add group to meta-alert 49 (sim=0.97) representing {'nikto'}
  Processed group 3/23 from {'vrfy'} phase with 766 alerts. Add group to meta-alert 25 (sim=0.82) representing {'vrfy'}
  Processed group 4/23 from {'hydra'} phase with 156 alerts. Add group to meta-alert 26 (sim=0.54) representing {'hydra', 'upload'}
  Processed group 5/23 from {'hydra'} phase with 101 alerts. Add group to meta-alert 26 (sim=0.52) representing {'hydra', 'upload'}
  Processed group 6/23 from {'hydra'} phase with 125 alerts. Add group to meta-alert 26 (sim=0.49) representing {'hydra', 'upload'}
  Processed group 7/23 from {'hydra'} phase with 107 alerts. Add group to meta-alert 26 (sim=0.54) representing {'hydra', 'upload'}
  Processed group 8/23 from {'hydra'} phase with 43 alerts. Add group to meta-alert 26 (sim=0.46) representing {'hydra', 'upload'}
  Processed group 9/23 from {'hydra'} phase with 148 alerts. Add group to meta-alert 26 (sim=0.49) representing {'hydra', 'upload'}
  Processed group 10/23 from {'hydra'} phase with 14 alerts. Add group to meta-alert 27 (sim=0.61) representing {'hydra'}
  Processed group 11/23 from {'hydra'} phase with 131 alerts. Add group to meta-alert 26 (sim=0.48) representing {'hydra', 'upload'}
  Processed group 12/23 from {'hydra'} phase with 126 alerts. Add group to meta-alert 26 (sim=0.54) representing {'hydra', 'upload'}
  Processed group 13/23 from {'hydra'} phase with 32 alerts. Add group to meta-alert 26 (sim=0.5) representing {'hydra', 'upload'}
  Processed group 14/23 from {'hydra'} phase with 184 alerts. Add group to meta-alert 26 (sim=0.5) representing {'hydra', 'upload'}
  Processed group 15/23 from {'hydra'} phase with 79 alerts. Add group to meta-alert 26 (sim=0.54) representing {'hydra', 'upload'}
  Processed group 16/23 from {'upload'} phase with 4 alerts. Add group to meta-alert 37 (sim=0.58) representing {'upload'}
  Processed group 17/23 from {'upload'} phase with 6 alerts. New meta-alert 55 generated. (sim=0.24)
  Processed group 18/23 from {'upload'} phase with 1 alerts. Add group to meta-alert 24 (sim=0.35) representing {'hydra', 'vrfy', 'upload'}
  Processed group 19/23 from {'exploit'} phase with 2 alerts. Add group to meta-alert 24 (sim=0.7) representing {'hydra', 'exploit', 'vrfy', 'upload'}
  Processed group 20/23 from {'exploit'} phase with 2 alerts. Add group to meta-alert 28 (sim=0.62) representing {'exploit'}
  Processed group 21/23 from {'exploit'} phase with 3 alerts. Add group to meta-alert 29 (sim=0.66) representing {'exploit'}
  Processed group 22/23 from {'exploit'} phase with 3 alerts. Add group to meta-alert 29 (sim=0.75) representing {'exploit'}
  Processed group 23/23 from {'exploit'} phase with 4 alerts. Add group to meta-alert 30 (sim=0.58) representing {'exploit'}

Results:
 delta = 0.5: 41 meta-alerts generated
 delta = 5: 15 meta-alerts generated

Meta-alerts are stored in data/out/aggregate/meta_alerts.txt

Alerts are stored in data/out/aggregate/alerts.txt
```

## 📁 Cấu Trúc Thư Mục Chi Tiết

```
dataset1_embedded_ML/
├── 📄 aggregate.py                 # Script chính - điểm vào của chương trình
├── 📄 aggregate_config.py          # File cấu hình toàn cục cho quy trình aggregation
├── 📄 attacktimes.py               # Định nghĩa các giai đoạn tấn công và thời gian
├── 📄 requirements.txt             # Các thư viện Python cần thiết
├── 📄 LICENSE                      # Giấy phép dự án
├── 📄 README.md                    # File tài liệu này
│
├── 📂 preprocessing/               # Xử lý dữ liệu đầu vào
│   ├── label.py                   # Gán nhãn cho các nhóm cảnh báo
│   ├── objects.py                 # Lớp Alert - đại diện cho một cảnh báo
│   ├── preprocess.py              # Hàm xử lý trước cảnh báo (parsing, lọc)
│   └── read_input.py              # Đọc và phân tích file đầu vào (OSSEC, Aminer)
│
├── 📂 clustering/                  # Nhóm cảnh báo theo thời gian
│   ├── objects.py                 # Lớp Group - đại diện cho nhóm cảnh báo
│   └── time_delta_group.py        # Nhóm cảnh báo dựa trên khoảng thời gian (delta)
│
├── 📂 similarity/                  # Tính toán độ tương tự
│   └── similarity.py              # Các hàm tính độ tương tự giữa các cảnh báo/nhóm
│
├── 📂 merging/                     # Gộp các nhóm thành meta-alert
│   ├── objects.py                 # Lớp MetaAlert, MetaAlertManager, KnowledgeBase
│   └── merge.py                   # Hàm gộp cảnh báo (merge)
│
├── 📂 evaluation/                  # Đánh giá hiệu suất
│   ├── evaluate.py                # Đánh giá chi tiết với đa tham số
│   ├── cross_validation.py        # Xác thực chéo (supervised learning)
│   ├── hierarchical_clustering.py # Phân cụm phân cấp
│   ├── mds.py                     # Multi-Dimensional Scaling
│   └── noise_evaluate.py          # Đánh giá tính bền vững với noise
│
├── 📂 samples/                     # Các mẫu và ví dụ
│   ├── sample.py                  # Ví dụ cơ bản nhất để chạy toàn bộ quy trình
│   ├── sample_similarity.py       # Ví dụ: tính độ tương tự giữa 2 cảnh báo
│   ├── sample_group_similarity.py # Ví dụ: tính độ tương tự giữa 2 nhóm cảnh báo
│   ├── sample_merge.py            # Ví dụ: gộp 2 cảnh báo
│   ├── sample_group_merge.py      # Ví dụ: gộp 2 nhóm cảnh báo
│   └── sample_hierarchical_clustering.py # Ví dụ: phân cụm phân cấp
│
└── 📂 data/                        # Dữ liệu đầu vào và đầu ra
    ├── 📂 aminer/                  # Cảnh báo từ hệ thống Aminer
    │   ├── aminer_cup.txt
    │   ├── aminer_insect.txt
    │   ├── aminer_onion.txt
    │   └── aminer_spiral.txt
    │
    ├── 📂 ossec/                   # Cảnh báo từ hệ thống OSSEC
    │   ├── ossec_cup.json
    │   ├── ossec_insect.json
    │   ├── ossec_onion.json
    │   └── ossec_spiral.json
    │
    ├── 📂 sample/                  # Tệp mẫu nhỏ để kiểm tra
    │   ├── test_cup.txt
    │   └── test_spiral.txt
    │
    └── 📂 out/                     # Thư mục đầu ra (tạo khi chạy)
        ├── aggregate/              # Kết quả từ aggregate.py
        ├── sample/                 # Kết quả từ samples/
        └── evaluation/             # Kết quả từ evaluation/
```

---

## 📄 Mô Tả Chi Tiết Các File

### **File Chính (Root Level)**

#### `aggregate.py` 
- **Mục đích**: Script chính để chạy toàn bộ quy trình aggregation
- **Chức năng**:
  - Đọc file cấu hình từ `aggregate_config.py`
  - Nạp dữ liệu từ nhiều file cảnh báo (OSSEC, Aminer)
  - Nhóm cảnh báo theo thời gian (time delta grouping)
  - Gán nhãn cho các nhóm
  - Tính tương tự giữa các nhóm
  - Gộp các nhóm tương tự thành meta-alert
  - Lưu kết quả vào file output
- **Cách sử dụng**: `python3 aggregate.py`

#### `aggregate_config.py`
- **Mục đích**: File cấu hình toàn cục cho toàn bộ dự án
- **Các tham số chính**:
  - `files`: Danh sách file cảnh báo đầu vào (có thể từ nhiều IDS)
  - `deltas`: Khoảng thời gian (giây) để nhóm cảnh báo
  - `threshold`: Ngưỡng tương tự tối thiểu để gộp nhóm (0-1)
  - `group_strategy`: Chiến lược nhóm ('delta', 'type', 'bayes')
  - `max_val_limit`: Giới hạn giá trị trước khi thay bằng wildcard
  - `min_key_occurrence`: Tần suất xuất hiện tối thiểu của thuộc tính
  - `min_val_occurrence`: Tần suất xuất hiện tối thiểu của giá trị
  - `output_dir`: Đường dẫn lưu kết quả
- **Cách sử dụng**: Sửa các giá trị tham số rồi chạy `aggregate.py`

#### `attacktimes.py`
- **Mục đích**: Định nghĩa thời gian của các giai đoạn tấn công
- **Nội dung**: Chứa dictionary `phase` với thông tin thời gian bắt đầu/kết thúc cho các cuộc tấn công:
  - cup, spiral, insect, onion (các dataset khác nhau)
  - Mỗi dataset chứa các phase: nmap, nikto, vrfy, hydra, upload, exploit
  - Mỗi phase được định nghĩa bằng thời gian UTC bắt đầu và kết thúc
- **Sử dụng**: Làm ground truth để đánh giá độ chính xác của aggregation

#### `requirements.txt`
- **Mục đích**: Liệt kê các thư viện Python cần thiết
- **Nội dung**:
  - `cdifflib==1.2.5`: Thư viện so sánh chuỗi
  - `editdistance==0.5.3`: Tính khoảng cách Levenshtein
  - `astropy==5.3.3`: Công cụ thiên văn (sử dụng cho thống kê)
- **Cách sử dụng**: `pip install -r requirements.txt`

#### `LICENSE`
- **Mục đích**: Giấy phép dự án (thường là MIT hoặc Apache 2.0)

---

### **Thư mục `preprocessing/` - Xử lý Dữ Liệu Đầu Vào**

Thư mục này chịu trách nhiệm đọc, phân tích và xử lí dữ liệu cảnh báo thô.

#### `read_input.py`
- **Mục đích**: Đọc file cảnh báo từ các IDS khác nhau (OSSEC, Aminer)
- **Chức năng chính**:
  - `read_input()`: Hàm chính đọc file cảnh báo
  - Phát hiện định dạng file (JSON cho OSSEC, text cho Aminer)
  - Phân tích cảnh báo thành các đối tượng Alert
  - Nhóm cảnh báo theo thời gian (sử dụng module clustering)
- **Đầu vào**: Đường dẫn file, delta, loại input
- **Đầu ra**: Dictionary chứa các nhóm cảnh báo

#### `preprocess.py`
- **Mục đích**: Xử lý trước cảnh báo (parsing, trích xuất thuộc tính)
- **Chức năng**:
  - Trích xuất IP nguồn và đích từ cảnh báo  
  - Phân tích chuỗi cảnh báo theo các delimiter
  - Xử lý các định dạng khác nhau
- **Hàm chính**: 
  - `get_src_ip()`: Lấy IP nguồn
  - `get_dst_ip()`: Lấy IP đích

#### `objects.py`
- **Mục đích**: Định nghĩa lớp Alert
- **Lớp Alert**:
  - Đại diện cho một cảnh báo đơn lẻ
  - Chứa các thuộc tính như timestamp, src_ip, dst_ip, rule.description, v.v.
  - Có phương thức để chuyển đổi sang JSON

#### `label.py`
- **Mục đích**: Gán nhãn cho các nhóm cảnh báo (label)
- **Chức năng**:
  - `label_group()`: Gán nhãn tấn công cho một nhóm (từ attacktimes.py)
  - So sánh thời gian cảnh báo với các giai đoạn tấn công đã biết
  - Ghi nhãn: TP (True Positive), FP (False Positive), TN (True Negative), FN (False Negative)

---

### **Thư mục `clustering/` - Nhóm Cảnh báo Theo Thời Gian**

Thư mục này nhóm các cảnh báo dựa trên khoảng cách thời gian (time delta).

#### `time_delta_group.py`
- **Mục đích**: Thiết lập các nhóm cảnh báo dựa trên khoảng thời gian (delta)
- **Chức năng chính**:
  - `get_time_delta_group_times()`: Nhóm các timestamp cảnh báo
  - Tìm các cảnh báo xảy ra trong khoảng thời gian gần nhau (delta)
  - Hợp nhất các nhóm nếu có overlap
  - Sắp xếp nhóm theo thời gian bắt đầu
- **Tham số**:
  - `timestamps`: Danh sách thời gian cảnh báo
  - `delta`: Khoảng thời gian (giây) để xem cảnh báo là "gần nhau"
- **Đầu ra**: Danh sách các nhóm thời gian

#### `objects.py`
- **Mục đích**: Định nghĩa lớp Group
- **Lớp Group**:
  - Đại diện cho một nhóm cảnh báo
  - Chứa danh sách các Alert trong nhóm
  - Có phương thức để tính bag-of-words (BoW) từ các cảnh báo
  - `create_bag_of_alerts()`: Tạo vector đặc trưng từ tập hợp cảnh báo

---

### **Thư mục `similarity/` - Tính Độ Tương Tự**

Thư mục này tính toán độ tương tự giữa các cảnh báo và nhóm cảnh báo.

#### `similarity.py`
- **Mục đích**: Tính độ tương tự giữa các cảnh báo (alerts) hoặc nhóm (groups)
- **Chức năng chính**:
  - `get_json_similarity()`: Tính tương tự giữa 2 JSON object (cảnh báo)
  - `get_dict_similarity()`: Tính tương tự giữa 2 dictionary  
  - So sánh từng thuộc tính (key-value)
  - Xử lý các kiểu dữ liệu khác nhau (dict, list, string, number)
  - Hỗ trợ weighted similarity (có trọng số)
- **Công thức**: 
  - similarity = match / (match + mismatch)
  - Giá trị từ 0 (hoàn toàn khác nhau) đến 1 (giống hệt nhau)
- **Tham số**:
  - `w`: Dictionary trọng số cho các thuộc tính (ví dụ: timestamp = 0)

---

### **Thư mục `merging/` - Gộp Cảnh báo Thành Meta-Alert**

Thư mục này gộp các nhóm cảnh báo tương tự thành meta-alert.

#### `objects.py`
- **Mục đích**: Định nghĩa các lớp cơ bản cho merging
- **Các lớp chính**:
  - `MetaAlert`: Đại diện cho một meta-alert (gộp của nhiều nhóm)
  - `MetaAlertManager`: Quản lý việc tạo và cập nhật meta-alerts
  - `KnowledgeBase`: Lưu trữ thông tin về các group đã xử lý
  - `Wildcard`: Đại diện cho giá trị wildcard (*)
  - `Mergelist`: List các giá trị có thể merge

#### `merge.py`
- **Mục đích**: Hàm để gộp (merge) nhiều cảnh báo thành một cảnh báo đại diện
- **Chức năng chính**:
  - `merge_json()`: Gộp danh sách cảnh báo JSON
  - Tạo "alert đại diện" (merged alert) từ tập hợp cảnh báo
  - Xử lý các giá trị khác nhau:
    - Nếu giá trị giống nhau → giữ nguyên
    - Nếu khác nhau → tạo Mergelist hoặc Wildcard
  - Áp dụng các tham số lọc (min_key_occurrence, min_val_occurrence, max_val_limit)
- **Tham số**:
  - `alerts`: Danh sách cảnh báo cần gộp
  - `max_val_limit`: Giới hạn số giá trị trong mergelist
  - `min_key_occurrence`: Lọc thuộc tính không phổ biến
  - `min_val_occurrence`: Lọc giá trị không phổ biến

---

### **Thư mục `evaluation/` - Đánh Giá Hiệu Suất**

Thư mục này chứa các script để đánh giá độ chính xác và hiệu suất của phương pháp.

#### `evaluate.py`
- **Mục đích**: Đánh giá chi tiết hiệu suất với nhiều tham số
- **Chức năng**:
  - Chạy aggregation với các tham số khác nhau (delta, threshold)
  - So sánh kết quả với ground truth (từ attacktimes.py)
  - Tính toán metrics: TP, FP, TN, FN, TPR, FPR, Precision, F1-score
  - Xuất kết quả vào file CSV để phân tích
- **Đầu ra**: 
  - `data/out/evaluation/evaluation.txt`: Chi tiết metrics
  - `data/out/evaluation/number_groups.txt`: Số lượng groups

#### `cross_validation.py`
- **Mục đích**: Sử dụng supervised learning để đánh giá
- **Chức năng**:
  - Chia dữ liệu thành training và test set
  - Huấn luyện mô hình phân loại
  - Đánh giá độ chính xác của phân loại

#### `hierarchical_clustering.py`
- **Mục đích**: Sử dụng phân cụm phân cấp (Hierarchical Clustering)
- **Chức năng**:
  - Dùng dendrogram để visualize cấu trúc cụm
  - Tạo R script để vẽ biểu đồ
  - So sánh với phương pháp incremental aggregation

#### `mds.py`
- **Mục đích**: Multi-Dimensional Scaling (MDS)
- **Chức năng**:
  - Tạo ma trận độ tương tự
  - Reduce chiều dữ liệu để visualization
  - Giúp visualize mối quan hệ giữa các cảnh báo

#### `noise_evaluate.py`
- **Mục đích**: Đánh giá tính bền vững khi có noise/outlier
- **Chức năng**:
  - Thêm noise vào dữ liệu
  - Đo hiệu suất với dữ liệu bị nhiễm
  - Đánh giá robustness của phương pháp

---

### **Thư mục `samples/` - Các Ví Dụ Mẫu**

Thư mục này chứa các script ví dụ để hiểu từng bước của quy trình.

#### `sample.py`
- **Mục đích**: Chạy toàn bộ quy trình trên dữ liệu mẫu nhỏ
- **Khác với aggregate.py**: Sử dụng file cấu hình trong script thay vì file riêng
- **Đầu vào**: `data/sample/test_cup.txt`, `data/sample/test_spiral.txt`
- **Cách sử dụng**: 
  ```bash
  cp samples/sample.py ./sample.py
  python3 sample.py
  ```

#### `sample_similarity.py`
- **Mục đích**: Ví dụ về tính độ tương tự giữa 2 cảnh báo
- **Cách sử dụng**: Tạo 2 cảnh báo mẫu, so sánh độ tương tự
- **Đầu ra**: In độ tương tự ra console

#### `sample_group_similarity.py`
- **Mục đích**: Ví dụ về tính độ tương tự giữa 2 nhóm cảnh báo
- **Chức năng**: So sánh similarity của 2 Group objects

#### `sample_merge.py`
- **Mục đích**: Ví dụ về gộp 2 hoặc nhiều cảnh báo
- **Chức năng**: 
  - Tạo 2-3 cảnh báo mẫu
  - Gọi hàm merge để tạo merged alert
  - In kết quả merge

#### `sample_group_merge.py`
- **Mục đích**: Ví dụ về gộp 2 nhóm cảnh báo
- **Chức năng**: Gộp 2 Group objects thành một Group kết quả

#### `sample_hierarchical_clustering.py`
- **Mục đích**: Ví dụ về sử dụng hierarchical clustering
- **Chức năng**: 
  - Tạo ma trận độ tương tự
  - Áp dụng hierarchical clustering
  - Vẽ dendrogram

---

### **Thư mục `data/` - Dữ Liệu Đầu Vào/Đầu Ra**

#### `data/aminer/` - Cảnh báo từ Aminer
- **Mục đích**: Chứa file cảnh báo từ Aminer (Log Data Anomaly Miner)
- **Định dạng**: Text file
- **Các file**:
  - `aminer_cup.txt`: Dataset CUP
  - `aminer_insect.txt`: Dataset INSECT  
  - `aminer_onion.txt`: Dataset ONION
  - `aminer_spiral.txt`: Dataset SPIRAL

#### `data/ossec/` - Cảnh báo từ OSSEC
- **Mục đích**: Chứa file cảnh báo từ OSSEC
- **Định dạng**: JSON file
- **Các file**:
  - `ossec_cup.json`: Dataset CUP
  - `ossec_insect.json`: Dataset INSECT
  - `ossec_onion.json`: Dataset ONION
  - `ossec_spiral.json`: Dataset SPIRAL

#### `data/sample/` - Dữ Liệu Mẫu
- **Mục đích**: File mẫu nhỏ để test toàn bộ quy trình nhanh
- **Các file**:
  - `test_cup.txt`: Cảnh báo mẫu từ Aminer
  - `test_spiral.txt`: Cảnh báo mẫu từ Aminer

#### `data/out/` - Kết Quả Đầu Ra
- **Mục đích**: Lưu trữ kết quả output (được tạo khi chạy script)
- **Cấu trúc**:
  - `data/out/aggregate/`: Kết quả từ `aggregate.py`
  - `data/out/sample/`: Kết quả từ `samples/sample.py`
  - `data/out/evaluation/`: Kết quả từ evaluation scripts

---

## 🔄 Quy Trình Aggregation Chi Tiết

```
┌─────────────────────────────────────────────────────────────────┐
│  1. ĐỌC DỮ LIỆU (read_input.py)                               │
│     - Đọc file OSSEC (.json) và Aminer (.txt)                  │
│     - Tạo các Alert objects từ dữ liệu thô                     │
└──────────────────┬──────────────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────────────┐
│  2. NHÓM CẢNH BÁO (time_delta_group.py)                        │
│     - Nhóm cảnh báo dựa trên khoảng thời gian (delta)          │
│     - Tạo Group objects từ các cảnh báo gần nhau               │
└──────────────────┬──────────────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────────────┐
│  3. GÁN NHÃN (label.py)                                         │
│     - Gán nhãn tấn công từ attacktimes.py                      │
│     - Xác định TP/FP/TN/FN dựa trên thời gian                  │
└──────────────────┬──────────────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────────────┐
│  4. TẠO BAG-OF-WORDS (objects.py)                              │
│     - Tạo vector đặc trưng từ cảnh báo                         │
│     - Chuẩn bị cho tính tương tự                               │
└──────────────────┬──────────────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────────────┐
│  5. TÍNH ĐỘ TƯƠNG TỰ (similarity.py)                           │
│     - So sánh nhóm với các meta-alert hiện tại                 │
│     - Tính similarity score (0-1)                              │
└──────────────────┬──────────────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────────────┐
│  6. GỘP NHÓM (merge.py, objects.py)                            │
│     - Nếu similarity > threshold: thêm vào meta-alert          │
│     - Nếu không: tạo meta-alert mới                            │
│     - Gộp các cảnh báo thành cảnh báo đại diện                 │
└──────────────────┬──────────────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────────────┐
│  7. LƯU KẾT QUẢ (aggregate.py)                                 │
│     - Lưu meta-alerts vào output file                          │
│     - In thống kê (số lượng, thời gian xử lý)                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Cách Sử Dụng

### **1. Cài đặt dependencies**
```bash
pip install -r requirements.txt
```

### **2. Chạy với cấu hình mặc định**
```bash
python3 aggregate.py
```

### **3. Tùy chỉnh cấu hình**
Sửa file `aggregate_config.py`:
```python
deltas = [0.5, 5, 50]           # Thay đổi khoảng thời gian
threshold = 0.4                  # Thay đổi ngưỡng tương tự
max_val_limit = 5                # Giới hạn giá trị trong merge
min_key_occurrence = 0.2         # Tần suất thuộc tính tối thiểu
```

### **4. Chạy ví dụ mẫu**
```bash
cp samples/sample.py ./sample.py
python3 sample.py
```

### **5. Chạy đánh giá**
```bash
cp evaluation/evaluate.py ./evaluate.py
python3 evaluate.py
```

---

## 📊 Thông Số Chính

| Thông Số | Ý Nghĩa | Giá Trị Mặc Định |
|----------|---------|-----------------|
| **delta** | Khoảng thời gian (s) để nhóm cảnh báo | [0.5, 5] |
| **threshold** | Ngưỡng tương tự để gộp nhóm (0-1) | 0.3 |
| **max_val_limit** | Max giá trị trước wildcard | 10 |
| **min_key_occurrence** | Min tần suất thuộc tính (0-1) | 0.1 |
| **min_val_occurrence** | Min tần suất giá trị (0-1) | 0.1 |
| **alignment_weight** | Trọng số alignment | 0.1 |

---

## 📚 Metrics Đánh Giá

- **TP (True Positive)**: Cảnh báo đích được nhóm chính xác
- **FP (False Positive)**: Cảnh báo không liên quan bị nhóm chung
- **TN (True Negative)**: Cảnh báo đích được tách riêng
- **FN (False Negative)**: Cảnh báo đích bị tách riêng

Từ đó tính:
- **TPR (True Positive Rate)** = TP / (TP + FN)
- **FPR (False Positive Rate)** = FP / (FP + TN)
- **Precision** = TP / (TP + FP)
- **F1-score** = 2 × (Precision × TPR) / (Precision + TPR)

---

## 🔍 Lưu Ý Quan Trọng

1. **Thứ tự xử lý**: Cảnh báo được xử lý tuần tự, nên kích thước meta-alert phụ thuộc thứ tự input
2. **Giới hạn memory**: Với `max_groups_per_meta_alert=25`, mỗi meta-alert chứa tối đa 25 nhóm
3. **Trọng số**: Thường đặt `w['timestamp'] = 0` vì timestamp thay đổi liên tục
4. **Ground truth**: File `attacktimes.py` chứa thông tin tấn công để đánh giá

---

## 📖 Tài Liệu Tham Khảo

Nếu sử dụng repository này, vui lòng trích dẫn các công bố:

* Landauer M., Skopik F., Wurzenberger M., Rauber A.: [Dealing with Security Alert Flooding: Using Machine Learning for Domain-independent Alert Aggregation.](https://dl.acm.org/doi/full/10.1145/3510581) ACM Transactions on Privacy and Security, 25(3), 1-36. \[[PDF](https://dl.acm.org/doi/pdf/10.1145/3510581)\]

---

## 💡 Ví Dụ Thực Tế

### Ví dụ 1: Chạy Aggregation Cơ Bản
```bash
# Chạy toàn bộ quy trình với cấu hình mặc định
python3 aggregate.py

# Kết quả sẽ được lưu tại:
# - data/out/aggregate/meta_alerts.txt (meta-alerts)
# - data/out/aggregate/alerts.txt (original alerts)
```

### Ví dụ 2: Tùy chỉnh Tham Số
```python
# Sửa aggregate_config.py:
files = [['data/ossec/ossec_cup.json', 'data/aminer/aminer_cup.txt']]  # Chỉ 1 dataset
deltas = [1.0, 10.0]  # Khoảng thời gian lớn hơn
threshold = 0.5       # Ngưỡng cao hơn (khắt khe hơn)

# Chạy
python3 aggregate.py
```

### Ví dụ 3: Chạy Mẫu Đơn Giản
```bash
# Chạy trên dữ liệu mẫu nhỏ
cp samples/sample.py ./sample.py
python3 sample.py

# Kết quả sẽ được lưu tại:
# - data/out/sample/meta_alerts.txt
```

### Ví dụ 4: Đánh Giá Hiệu Suất
```bash
# Chạy với nhiều tham số khác nhau
cp evaluation/evaluate.py ./evaluate.py
python3 evaluate.py

# Kết quả: data/out/evaluation/evaluation.txt (CSV format)
# Có thể import vào Excel/Python để phân tích
```

---

## 🎯 Các Trường Hợp Sử Dụng

### 1. **Giảm Thể Tích Cảnh Báo (Alert Reduction)**
- Dùng delta nhỏ (0.5s) để gom cảnh báo từng cuộc tấn công
- Kết quả: Từ hàng ngàn cảnh báo xuống vài chục meta-alerts
- Lợi ích: Dễ dàng phân tích của team SOC

### 2. **Phân Tích Tương Quan (Correlation Analysis)**
- So sánh alerts từ nhiều IDS (OSSEC + Aminer)
- Tìm cảnh báo giống nhau từ các hệ thống khác nhau
- Kết quả: Hiểu rõ hơn về các mối đe dọa

### 3. **Nghiên Cứu & Đánh Giá**
- Dùng evaluation scripts để so sánh các tham số
- Tìm cấu hình tối ưu cho dataset của bạn
- Kết quả: Báo cáo F1-score, precision, recall

### 4. **Tạo Signature (Pattern Recognition)**
- Từ merged alerts, tạo rules/signatures cho IDS
- Phát hiện các cuộc tấn công tương tự trong tương lai
- Kết quả: Cải thiện detection rate

---

## ❓ Câu Hỏi Thường Gặp

**Q: Tại sao delta = 0.5 lại tạo ra nhiều group hơn delta = 5?**  
A: delta = 0.5 nghĩa là cảnh báo cách nhau 0.5s được nhóm chung. Vì vậy nó tạo nhiều nhóm nhỏ. delta = 5 thìhoàn toàn thịnh lợi, các cảnh báo trong 5s được nhóm chung, nên ít nhóm hơn.

**Q: Threshold 0.3 có nghĩa gì?**  
A: Threshold 0.3 nghĩa là nếu similarity ≥ 0.3, nhóm sẽ được thêm vào meta-alert hiện tại. Nếu < 0.3, tạo meta-alert mới.

**Q: Wildcard (*) được sử dụng khi nào?**  
A: Khi giá trị của 1 field xuất hiện quá nhiều lần khác nhau (vượt max_val_limit = 10), thay vì liệt kê tất cả, dùng wildcard để đại diện.

**Q: Merged alert là gì?**  
A: Đó là cảnh báo đại diện của một nhóm. Gộp các thuộc tính chung từ tất cả cảnh báo trong nhóm.

**Q: Có thể chạy trên dữ liệu real-time không?**  
A: Phiên bản hiện tại thiết kế cho forensic analysis (dữ liệu đã được lưu). Online analysis cần sửa đổi code.

---

## 🤝 Đóng Góp

Nếu bạn muốn đóng góp cho dự án:
1. Fork repository
2. Tạo feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push branch (`git push origin feature/amazing-feature`)
5. Mở Pull Request

---

## 📞 Liên Hệ & Hỗ Trợ

Nếu có câu hỏi hoặc vấn đề, vui lòng:
- Tạo Issue trên GitHub
- Xem tài liệu tham khảo (PDF) trong phần References
- Liên hệ tác giả (thông tin trong paper)

---

## 📝 Ghi Chú Cuối

**Dự án này là kết quả của nghiên cứu khoa học**, có thể được sử dụng trong:
- Hệ thống SOC (Security Operations Center)
- Nghiên cứu bảo mật
- Phân tích cảnh báo IDS
- Machine learning cho cybersecurity

**Luôn tuân theo các quy định bảo mật** khi sử dụng dữ liệu thực tế!

---

**Cuối cùng cập nhật**: April 10, 2026
