**Tóm tắt nhanh**  
- Hoàn tất: liệt kê + đọc tất cả file trong thư mục evaluation. Dưới đây là danh sách file, mô tả ngắn, và các output thực tế (file có trong workspace) + cách dùng.

**File & cách dùng**
- **cross_validation:** cross_validation.py  
  - Mô tả: Cross‑validation (leave‑one‑out) giữa các bộ dữ liệu; huấn luyện MetaAlert từ các file khác và đánh giá file bị bỏ lại.  
  - Chạy: `python evaluation/cross_validation.py` (chạy từ thư mục gốc).  
  - Output (tồn tại):  
    - sim_list.txt: CSV (threshold,delta,label,prediction,correct,group_id,similarity) — kiểm tra dự đoán từng group.  
    - cross_corr.txt: metrics per (threshold,delta,attack): tp,fp,fn,tn,tpr,fpr,prec,f1 — dùng để vẽ/so sánh hiệu năng.  
    - reductions.txt: thống kê giảm groups/alerts — dùng để đo giảm tải.  
    - attack_similarities_matrix_0_2.txt, attack_similarities_matrix_0_3.txt, attack_similarities_matrix_0_4.txt: ma trận similarity (trung bình) — dùng cho heatmap/ma trận khoảng cách.  
    - confusion_matrix_0_2.txt, confusion_matrix_0_3.txt, confusion_matrix_0_4.txt: confusion matrix counts — dùng cho heatmap/đọc trực tiếp.

- **evaluate:** evaluate.py  
  - Mô tả: Chạy toàn bộ mô hình trên tập dữ liệu (không cross‑validation), tính các metric tổng hợp, số nhóm, thời gian.  
  - Chạy: `python evaluation/evaluate.py`.  
  - Output (tồn tại):  
    - evaluation.txt: CSV tổng hợp (threshold,delta,attack,tp,fp,fn,tn,tpr,fpr,prec,f1,groups,meta_alerts,reduction,groups_alerts,...) — để phân tích chi tiết per-attack/per-delta.  
    - number_groups.txt: danh sách số nhóm theo file & delta — dùng để kiểm tra phân bố nhóm.

- **hierarchical_clustering:** hierarchical_clustering.py  
  - Mô tả: Sinh code R cho hierarchical clustering dựa trên KnowledgeBase.  
  - Chạy: `python evaluation/hierarchical_clustering.py`.  
  - Output (tồn tại):  
    - hierarchical_clustering.R: script R (sử dụng data.tree, ggdendro, ...) — mở/ chạy trong R để vẽ dendrogram/treemap.

- **mds:** mds.py  
  - Mô tả: Tạo ma trận similarity giữa tất cả group (dùng để MDS/embedding).  
  - Chạy: `python evaluation/mds.py`.  
  - Output (tồn tại):  
    - mds_sim_matrix_meta.txt: meta (group_id,class,file) — dùng để gán label khi vẽ.  
    - mds_sim_matrix.txt: ma trận similarity (dòng = group, cột = group) — đưa vào MDS (chuyển sang distance bằng 1 - sim nếu cần).

- **noise_evaluate:** noise_evaluate.py  
  - Mô tả: Đánh giá ảnh hưởng của mức noise khác nhau (false alarms) lên hiệu năng.  
  - Chạy: `python evaluation/noise_evaluate.py`.  
  - Output (tồn tại):  
    - sim_list.txt: tương tự sim_list ở cross_validation, cho từng noise level.  
    - noise.txt: metrics per (threshold,delta,attack,noise,tp,fp,fn,tn,tpr,fpr,prec,f1) — dùng để vẽ performance theo noise.  
    - reductions.txt: reduction stats theo noise.  
    - noise_number_groups.txt: số nhóm theo file/delta/noise.  
    - attack_similarities_matrix_0_3.txt, confusion_matrix_0_3.txt: ma trận tương ứng cho threshold 0.3.

**Ghi chú vận hành / cách dùng chung**  
- Mỗi script có tham số/hard‑coded lists (files, deltas, thresholds, threshold mặc định, v.v.). Chỉnh trong file nếu muốn dải khác.  
- Chạy từ thư mục gốc của project: `python evaluation/<tên_file>.py`.  
- Các file output là CSV/plain text: dễ dùng để vẽ bằng Python (pandas/matplotlib/seaborn) hoặc R. Ma trận similarity có thể chuyển thành distance = 1 - similarity trước khi chạy MDS/clustering.  
- Nếu cần, tôi có thể: (1) tạo script nhỏ để load & vẽ confusion matrix/attack similarities, (2) chuyển ma trận similarity sang định dạng distance và chạy MDS, hoặc (3) thêm CLI args vào các script để linh hoạt. Bạn muốn tôi làm mục nào tiếp theo?You've used 51% of your weekly rate limit. Your weekly rate limit will reset on April 27 at 7:00 AM. [Learn More](https://aka.ms/github-copilot-rate-limit-error)