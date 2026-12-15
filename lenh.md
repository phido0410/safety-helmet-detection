# Lệnh chạy web kiểm định nhãn SHEL5K (Tuần 2)

Chạy mọi lệnh từ thư mục gốc `DATN`:

```bash
cd ~/Desktop/DATN
```

## 1. Mở trang kiểm định

```bash
open -a "Google Chrome" reports/audit/review.html
```

- Trang là tệp HTML mở thẳng trong trình duyệt, không cần máy chủ. Có thể dùng `open reports/audit/review.html` để mở bằng trình duyệt mặc định.
- Ảnh đọc từ `data/SHEL5K/Images` (5.000 ảnh, không có trong git), nên thư mục này phải còn trên máy.
- Có 2 tab: **Mẫu ngẫu nhiên** (300 ảnh, seed 42) và **Kiểm tra riêng** (20 ảnh nghi trùng nhãn hoặc mâu thuẫn).
- Phím tắt: `→` / `←` chuyển ảnh, `Enter` = "Đã xem, tiếp".
- Ô chọn nguồn ở đầu trang: SHEL5K hoặc OOD-1..4 (chỉ xem: nhãn AI gán, ảnh trên phiếu sinh viên đã kiểm tra, cách kiểm định
  từng tập). Ảnh ngoài miền đọc từ `data/<đợt>/images`, cũng không có trong git.

## 2. Xem lại kết quả đã kiểm định

Trình duyệt mới mở trang sẽ hiện "Đã xem 0/300". Muốn nạp lại kết quả cũ thì bấm **Nhập CSV** và chọn tệp
`reports/audit/label_audit_results.csv`.

## 3. Lưu kết quả sau khi sửa

Bấm **Xuất CSV**. Trình duyệt tải tệp `label_audit_results.csv` về thư mục Downloads, rồi chép vào dự án:

```bash
mv ~/Downloads/label_audit_results.csv reports/audit/label_audit_results.csv
```

## 4. Tính tỉ lệ lỗi và khoảng tin cậy 95% (Wilson)

```bash
.venv/bin/python scripts/summarize_label_audit.py --csv reports/audit/label_audit_results.csv
```

In kết quả ra màn hình và ghi `reports/audit/audit_summary.json`.

## 5. Tạo lại trang (chỉ khi cần)

```bash
.venv/bin/python scripts/prepare_label_audit.py
```

- Lệnh này lấy lại mẫu 300 ảnh (seed 42) và chạy YOLO26l (`weights/yolo26l.pt`) để gợi ý người bị thiếu nhãn.
- Nó ghi đè `review.html` và `audit_items.json` từ tệp mẫu `scripts/audit_review_template.html` (không xóa tệp mẫu này).
- Tệp kết quả CSV không bị đụng tới.
- Trang do lệnh này tạo chỉ có SHEL5K. Muốn có cả tập ngoài miền (không chạy lại YOLO) thì chạy:

```bash
.venv/bin/python scripts/build_review_page.py
```
