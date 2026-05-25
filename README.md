# Alert Aggregation and Abstraction for Reducing Security Alert Flooding

Mã nguồn thực nghiệm cho khóa luận tốt nghiệp của Trường Đại học Công Nghệ - Đại học Quốc gia Hà Nội tháng 5/2026

**Gom nhóm và trừu tượng hóa cảnh báo nhằm hạn chế tình trạng ngập lụt trong giám sát an ninh**

## 1. Mở đầu
Trong các hệ thống giám sát an ninh mạng, số lượng cảnh báo sinh ra liên tục có thể rất lớn. Hiện tượng này gây ra tình trạng **Ngập lụt cảnh báo (alert flooding)** khiến chuyên gia phân tích khó xử lý thủ công, bỏ sót cảnh báo quan trọng và mất nhiều thời gian với các cảnh báo trùng lặp hoặc thiếu ngữ cảnh.

Repo này triển khai và thực nghiệm phương pháp gom nhóm và trừu tượng hóa cảnh báo, trong đó các cảnh báo được gom thành các nhóm cảnh báo và sau đó được tổng quát hóa thành các siêu cảnh báo nhằm giảm số lượng cảnh báo cần phân tích.

## 2. Mục tiêu

Mục tiêu chính của mã nguồn là:

- Gom nhóm các cảnh báo an ninh có liên quan với nhau.
- Trừu tượng hóa các nhóm cảnh báo thành meta-alert.
- Đánh giá khả năng giảm số lượng cảnh báo.
- Đánh giá chất lượng gom nhóm bằng các chỉ số như Precision, Recall, F1, TPR và FPR.
- So sánh kết quả giữa phương pháp gốc và phương pháp cải tiến.

## 3. Phương pháp

Phương pháp thực nghiệm gồm các bước chính:

1. **Gom nhóm ban đầu theo thời gian**

   Các cảnh báo được sắp xếp theo thời gian và gom vào cùng một nhóm nếu khoảng cách thời gian giữa chúng không vượt quá ngưỡng `delta`.

2. **Tinh chỉnh nhóm bằng độ tương đồng nội dung**

   Sau bước gom nhóm theo thời gian, các cảnh báo trong nhóm được so sánh dựa trên độ tương đồng nội dung. Khóa luận sử dụng độ tương đồng dạng **field-level weighted Jaccard**, trong đó các trường cảnh báo có thể được gán trọng số khác nhau.

3. **Trừu tượng hóa thành meta-alert**

   Các nhóm cảnh báo tương đồng được hợp nhất và biểu diễn dưới dạng meta-alert.

4. **Đánh giá thực nghiệm**

   Kết quả được đánh giá trên bộ dữ liệu được hình thành từ AIT LDS v1.1, gồm các cảnh báo dựa trên kịch bản tấn công chính, và kịch bản tăng số lượng cảnh báo.

## 4. Cách cài đặt

1. **Clone mã nguồn**
```bash
git clone https://github.com/Chi290804/AlertAggregationAndAbstraction.git
cd AlertAggregationAndAbstraction
```
2. **Cài đặt thư viện**
```bash
pip install -r src/requirements.txt
```
Sau đó có thể bắt đầu chạy các file chính của mã nguồn, bắt đầu bằng 
```bash
python3 src/aggregate.py
```