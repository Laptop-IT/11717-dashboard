# Ngành Hàng Laptop-IT – Báo cáo kinh doanh (repo 11717-dashboard)

Dashboard xem số liệu bán hàng, **chỉ để xem**: không nhập/sửa, không máy chủ, không đăng nhập.

Có **2 phiên bản**, giao diện và tính năng như nhau:

| Phiên bản | Ở đâu | Dùng khi nào |
|---|---|---|
| **React** (Vite + React + Tailwind + Recharts + Lucide) | thư mục `src/` | Phát triển, chỉnh sửa giao diện, chạy demo |
| **HTML một file** (HTML/CSS/JS thuần, không thư viện ngoài) | mẫu: `html/dashboard.html`<br>demo: `demo/dashboard-mau.html` | Mở bằng double-click, không cần mạng – đây là bản dùng hằng ngày với dữ liệu thật |

Tính năng chung: sidebar điều hướng (mở/đóng trên điện thoại), ô tìm kiếm, nút sáng/tối, chọn kỳ 7 ngày / 30 ngày / 90 ngày / Từ đầu năm / 12 tháng và ô **"Kỳ khác"** (Tháng này, Tháng trước, Quý này, Quý trước, Cả năm…), tất cả đều so với cùng kỳ năm trước, ô **"Điểm nhấn"** tự viết nhận xét từ số liệu, thẻ KPI có biểu đồ nhỏ 12 tháng và thanh tiến độ mục tiêu, **bộ lọc "Nhóm hàng" dùng chung** cho mọi trang (chọn một lần, chuyển trang vẫn giữ), bảng có tìm kiếm, sắp xếp, phân trang, trạng thái đang tải và trạng thái trống.

Các trang:

| Nhóm | Trang | Nội dung |
|---|---|---|
| Báo cáo | **Tổng quan** (Doanh thu, Nhóm hàng & khu vực, Cơ cấu, Sản phẩm) | 6 thẻ KPI, biểu đồ doanh thu, nhóm hàng, top thương hiệu, khu vực, cơ cấu doanh thu & laptop, bảng sản phẩm |
| Phân tích | **Siêu thị** | Doanh thu ngành hàng TB mỗi siêu thị theo loại shop, top/bottom 20 siêu thị, siêu thị tăng/giảm mạnh nhất so với cùng kỳ, danh sách siêu thị |
| Phân tích | **Xu hướng & mùa vụ** | Doanh thu theo tháng các năm chồng lên nhau, doanh thu TB theo thứ, hệ số mùa vụ theo tháng, bản đồ nhiệt theo ngày |
| Phân tích | **Chuyên sâu nhóm hàng** | Bấm vào tên nhóm ở tiêu đề để chọn nhóm (Laptop, Máy in, Màn hình…). KPI của nhóm, tỷ trọng thương hiệu và doanh thu theo tháng, cơ cấu, kích thước màn hình (nếu có), giá bán TB theo thương hiệu, bảng sản phẩm của nhóm. Riêng Laptop có thêm tỷ trọng AI PC, Gaming, Chip, RAM |

> ⚠️ **Repo này chỉ chứa mã nguồn và DỮ LIỆU MẪU (số liệu giả).**
> Dữ liệu thật và mọi file tạo ra từ dữ liệu thật **không bao giờ** được đưa lên GitHub.

---

## 1. Cài đặt (làm một lần)

Cần có trên máy:

- **Node.js** 20 trở lên – https://nodejs.org (chỉ cần cho bản React)
- **Python** 3.10 trở lên – https://www.python.org (để đọc file Excel)
- **Git** – https://git-scm.com

Mở PowerShell trong thư mục dự án rồi chạy:

```powershell
npm install
```

```powershell
python -m pip install --user openpyxl
```

## 2. Chạy thử bản React (dữ liệu mẫu)

```powershell
npm run dev
```

Mở trình duyệt tới địa chỉ hiện ra (thường là http://localhost:5173). Bấm `Ctrl + C` trong cửa sổ PowerShell để tắt.

## 3. Build bản React

```powershell
npm run build
```

Kết quả nằm trong thư mục `dist/`. Xem thử bản build:

```powershell
npm run preview
```

## 4. Xem bản HTML một file (dữ liệu mẫu)

Double-click file `demo/dashboard-mau.html`. Không cần cài gì thêm.

Muốn tạo lại dữ liệu mẫu (sau khi sửa `scripts/tao_du_lieu_mau.py` hoặc `html/dashboard.html`):

```powershell
npm run du-lieu-mau
```

---

## 5. Cập nhật dữ liệu thật mỗi ngày

### Thiết lập lần đầu

1. Copy file `cau-hinh.example.json` thành `cau-hinh.json` (file này đã được `.gitignore`, không lên GitHub).
2. Sửa 2 đường dẫn trong `cau-hinh.json`:
   - `thuMucDuLieu`: thư mục chứa file Excel/CSV dữ liệu thật
   - `thuMucKetQua`: nơi lưu dashboard thật – **phải nằm NGOÀI thư mục repo**

Ví dụ:

```json
{
  "thuMucDuLieu": "C:\\Users\\ten\\OneDrive\\Du lieu that",
  "thuMucKetQua": "C:\\Users\\ten\\OneDrive\\Dashboard that",
  "tenFileHtml": "Nganh-Hang-Laptop-IT.html",
  "taoPdf": true,
  "ghiThemJson": false
}
```

`taoPdf`: `true` để tạo thêm bản PDF (cần có Microsoft Edge hoặc Google Chrome trên máy), `false` để bỏ qua.

**Mục tiêu doanh thu (tùy chọn):** thêm `mucTieu` vào `cau-hinh.json` để thẻ Doanh thu hiện thanh tiến độ so với mục tiêu năm (xem ở kỳ "Từ đầu năm"). Số tính bằng đồng; có thể đặt cho tổng và từng nhóm hàng:

```json
"mucTieu": {
  "2026": { "Tất cả": 6500000000000, "Laptop": 5900000000000, "Máy in, Fax": 150000000000 }
}
```

Hoặc chỉ đặt tổng: `"mucTieu": { "2026": 6500000000000 }`.

(Trong file JSON, dấu `\` phải viết thành `\\`.)

### Hằng ngày

**Double-click `cap-nhat.bat`.** Script sẽ:

1. Đọc mọi file `.xlsx` / `.csv` trong thư mục dữ liệu. Chỉ đọc, không sửa, không chép, không di chuyển file gốc.
2. Cộng gộp số liệu. Tên khách hàng, IMEI và mã đơn **không** được đưa vào dashboard.
3. Tạo file `Nganh-Hang-Laptop-IT.html` trong `thuMucKetQua` rồi tự mở ra.
4. Tạo thêm `Nganh-Hang-Laptop-IT.pdf` để gửi cho người xem bằng điện thoại (xem mục "Gửi dashboard cho người khác").
5. **Không commit, không push gì cả.**

Mỗi file Excel khoảng 500 nghìn dòng mất khoảng 2 phút để đọc. Script nhớ kết quả của các file không thay đổi (lưu trong `thuMucKetQua\_bo-nho-tam`), nên những lần sau chỉ đọc lại file mới hoặc file vừa sửa.

Cũng có thể chạy bằng lệnh:

```powershell
npm run cap-nhat
```

### Một link cố định + nút "Cập nhật dữ liệu"

**Double-click `mo-dashboard.bat`.** Trình duyệt mở link cố định **http://localhost:8717** (lưu vào dấu trang để lần sau mở nhanh).

- Trên thanh trên cùng có nút **Cập nhật dữ liệu**: bấm vào là script đọc lại file Excel (giống `cap-nhat.bat`), xong thì trang tự tải lại với số liệu mới. Đang cập nhật thì nút hiện "Đang cập nhật…"; di chuột lên nút để xem đang đọc tới file nào.
- Máy chủ chạy **ẩn trong nền** (không có cửa sổ), link dùng được cho tới khi tắt máy hoặc chạy `tat-dashboard.bat`. Báo "can't reach this page" / "refused to connect" nghĩa là máy chủ chưa chạy: double-click `mo-dashboard.bat` lại. Double-click khi máy chủ đang chạy thì chỉ mở thêm tab, không chạy trùng.
- Thông báo của máy chủ và các lần cập nhật được ghi vào `thuMucKetQua\_may-chu.log`.
- Chỉ mở được **trên máy này** (máy chủ chỉ nghe ở 127.0.0.1), máy khác trong mạng không vào được.
- http://localhost:8717/pdf mở bản PDF mới nhất.
- Mở file HTML bằng double-click hoặc gửi cho người khác thì **không** có nút cập nhật (nút chỉ hiện khi mở qua link localhost).
- Muốn máy chủ tự chạy khi bật máy (để link luôn mở được): bấm `Win + R`, gõ `shell:startup`, rồi đặt vào thư mục vừa mở một file `.vbs` (lưu dạng Unicode) gồm dòng `CreateObject("WScript.Shell").Run """<đường dẫn>\mo-dashboard.bat"" --khong-mo", 0, False`. Không dùng shortcut `.lnk` được nếu đường dẫn có chữ tiếng Việt có dấu. Muốn bỏ tự chạy thì xóa file `.vbs` đó.

Lỗi thường gặp:

| Thông báo | Cách xử lý |
|---|---|
| `Không mở được ... Hãy đóng file này trong Excel` | Đóng file Excel đó rồi chạy lại |
| `File ... thiếu cột: ...` | File mới bị đổi tên cột. Sửa tên cột cho khớp, hoặc báo người phát triển |
| `Chưa cài Python` | Cài Python, nhớ tích ô "Add python.exe to PATH" |

### Dữ liệu đầu vào cần có các cột

`Mã sản phẩm`, `Tên sản phẩm`, `Ngày xuất`, `Số lượng`, `Giá vốn`, `Hình thức xuất`, `Mã yêu cầu xuất`, `Khu vực trên BCNB`, `Ngành hàng`, `Nhóm hàng`, `Thương hiệu`, `CHIP`, `RAM`, `CHI TIẾT.AI`, `Online offline.Online/Offline`, `DOANH THU CUỐI`, `MÃ KHO`, `Kho xuất`, `TTLT.NHÓM SIÊU THỊ`, `Tỉnh/TP`, `SẢN PHẨM`, `SIZE`. Các cột khác được bỏ qua.

Khi script được nâng cấp để đọc thêm cột, lần chạy đầu tiên sau đó sẽ tự đọc lại toàn bộ file (khoảng 6 phút).

Cách tính:

- **Doanh thu** = tổng cột `DOANH THU CUỐI`
- **Lãi gộp** = doanh thu − (`Giá vốn` × `Số lượng`)
- **Số lượng** = tổng `Số lượng` (dòng âm là hàng trả lại, đã được trừ)
- **Số đơn** = số `Mã yêu cầu xuất` khác nhau có số lượng dương
- **Trả góp** = dòng có `Hình thức xuất` chứa chữ "trả góp"
- **Siêu thị**: theo cột `MÃ KHO`; "TB mỗi siêu thị" chỉ tính siêu thị có doanh thu trong kỳ
- **Hệ số mùa vụ**: doanh thu TB mỗi ngày của tháng ÷ doanh thu TB mỗi ngày của cả năm
- **Tỷ trọng laptop AI**: doanh thu (AI PC + Copilot+ PC) ÷ doanh thu laptop
- **Cùng kỳ năm trước**: đúng các ngày đó của năm trước. Ví dụ "Từ đầu năm" 01/01/2026 – 21/11/2026 so với 01/01/2025 – 21/11/2025

### Gửi dashboard cho người khác

| File | Xem trên | Ghi chú |
|---|---|---|
| `Nganh-Hang-Laptop-IT.html` | Máy tính (double-click), Android (mở bằng **Chrome**) | Đầy đủ chức năng: chọn kỳ, chọn nhóm hàng, tìm kiếm |
| `Nganh-Hang-Laptop-IT.pdf` | **Mọi thiết bị**, kể cả iPhone/iPad, mở thẳng trong Zalo | Ảnh chụp 4 trang chính theo kỳ "Từ đầu năm", không bấm chọn được |

- iPhone/iPad **không chạy được** file HTML khi mở từ Zalo, Mail hay ứng dụng Tệp (chỉ xem trước). File sẽ hiện hướng dẫn thay vì trang trống. Hãy gửi bản PDF, hoặc mở HTML bằng ứng dụng *Documents by Readdle*.
- Đây là số liệu nội bộ: chỉ gửi qua kênh nội bộ của công ty, không đăng lên nơi công khai.
- Muốn tự tạo PDF từ một file HTML bất kỳ: mở file đó với đuôi `#ban-in` trong trình duyệt rồi bấm In (Ctrl + P), chọn "Lưu dưới dạng PDF".

---

## 6. Bảo vệ dữ liệu thật

- `.gitignore` chặn: mọi file Excel, CSV (trừ `du-lieu-mau/`), `cau-hinh.json`, ảnh chụp màn hình và các thư mục kết quả.
- Script cập nhật **từ chối** ghi kết quả từ dữ liệu thật vào trong thư mục repo.
- File dashboard thật được đánh dấu là "không phải dữ liệu mẫu" (`duLieuMau` = false), nên lệnh kiểm tra phát hiện được ngay.
- Kiểm tra trước khi commit/push (liệt kê file sẽ lên GitHub và cảnh báo nếu có dữ liệu thật):

```powershell
npm run kiem-tra
```

Lệnh này còn so mã và tên sản phẩm trong repo với dữ liệu thật đã xử lý (lưu ngoài repo) để chắc chắn không có tên thật nào bị lọt.

Trên máy này đã cài sẵn git hook `pre-commit`: mỗi lần commit sẽ tự chạy kiểm tra và **chặn commit** nếu phát hiện vấn đề.

---

## 7. Cấu trúc thư mục

```
├─ src/                    Mã nguồn bản React
├─ public/data/            du-lieu-mau.json – dữ liệu mẫu cho bản React
├─ html/dashboard.html     Mẫu bản HTML một file (chưa có dữ liệu)
├─ demo/dashboard-mau.html Bản HTML một file với dữ liệu mẫu
├─ du-lieu-mau/            File CSV mẫu (số liệu giả, cùng 50 cột như dữ liệu thật)
├─ scripts/
│   ├─ xu_ly_du_lieu.py    Đọc Excel/CSV → số liệu tổng hợp → JSON + HTML
│   ├─ may_chu.py          Máy chủ trên máy này cho link cố định + nút cập nhật
│   ├─ tao_du_lieu_mau.py  Sinh dữ liệu mẫu giả
│   └─ kiem_tra_bao_mat.py Kiểm tra không có dữ liệu thật trước khi push
├─ cap-nhat.bat            Double-click để cập nhật dashboard thật
├─ mo-dashboard.bat        Double-click để mở link cố định http://localhost:8717 (có nút cập nhật)
├─ tat-dashboard.bat       Tắt máy chủ chạy ẩn của link trên
└─ cau-hinh.example.json   Mẫu file cấu hình (copy thành cau-hinh.json)
```

## 8. GitHub Pages (tùy chọn)

Chỉ dùng để chạy **bản demo với dữ liệu mẫu**: chạy `npm run build`, rồi đưa thư mục `dist/` lên GitHub Pages (ví dụ qua GitHub Actions). Tuyệt đối không đưa file dashboard thật lên Pages.

## Ghi chú

Bố cục giao diện tham khảo từ [shadcn-admin](https://github.com/satnaing/shadcn-admin) (MIT) theo phong cách shadcn/ui. Mã nguồn trong repo này được viết mới, không sao chép mã của template.
