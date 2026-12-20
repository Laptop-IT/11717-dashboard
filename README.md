# Ngành Hàng Laptop-IT – Báo cáo kinh doanh (repo 11717-dashboard)

Dashboard xem số liệu bán hàng, **chỉ để xem**: không nhập/sửa, không máy chủ, không đăng nhập.

Có **2 phiên bản**. Bản HTML là bản dùng hằng ngày và có đủ tính năng mới nhất (bộ lọc chọn nhiều, Hãng/Năm/Tháng, so kỳ liền trước…); bản React là bản cũ, đọc dữ liệu mẫu cũ trong `public/data/`, chưa có các tính năng này:

| Phiên bản | Ở đâu | Dùng khi nào |
|---|---|---|
| **React** (Vite + React + Tailwind + Recharts + Lucide) | thư mục `src/` | Khung để sau này làm web nội bộ; hiện chỉ để tham khảo |
| **HTML một file** (HTML/CSS/JS thuần, không thư viện ngoài) | mẫu: `html/dashboard.html`<br>demo: `demo/dashboard-mau.html` | Mở bằng double-click, không cần mạng – đây là bản dùng hằng ngày với dữ liệu thật |

Tính năng chung: sidebar điều hướng (mở/đóng trên điện thoại), ô tìm kiếm, nút sáng/tối, bảng có tìm kiếm, sắp xếp, phân trang, trạng thái đang tải và trạng thái trống.

**Bộ lọc (bản HTML)** – dùng chung cho mọi trang, chuyển trang vẫn giữ, và **chọn được nhiều** cùng lúc:

- **Nhóm hàng** (vd. Laptop + Máy in) và **Hãng** (chỉ hiện các hãng có bán trong nhóm đang chọn).
- **Thời gian**: nút 7 ngày / 30 ngày / Từ đầu năm, **hoặc** chọn **Năm** và **Tháng** (vd. tháng 9 + 10 + 11 của năm 2025 và 2026). Chọn Năm/Tháng thì nút kỳ tự bỏ chọn và ngược lại. Không chọn năm = năm mới nhất; không chọn tháng = cả năm.
- Thẻ KPI, biểu đồ, siêu thị so với **cùng kỳ năm trước**.
- Ô **"Điểm nhấn"** so với **kỳ liền trước**: 7 ngày ↔ 7 ngày trước đó, 30 ngày ↔ 30 ngày trước đó, các tháng chọn liền nhau ↔ cùng số tháng ngay trước (T9–T11 ↔ T6–T8), tháng không liền nhau ↔ tháng ngay trước từng tháng; Từ đầu năm / cả năm ↔ cùng kỳ năm trước.
- **Tỷ trọng laptop gaming** nằm trong thẻ "Cơ cấu laptop", ngay dưới Laptop AI (trang Tổng quan và Chuyên sâu Laptop).
- **Phân khúc giá** (… 25–30 tr, 30–35 tr, Trên 35 tr): bấm vào một khoảng giá để xổ ra các hãng trong khoảng giá đó.
- Phần siêu thị (trong trang **Theo miền**) lọc theo nhóm hàng; khi lọc theo hãng, số siêu thị vẫn tính theo nhóm hàng (có ghi chú trên trang).
- Dashboard **không có lãi gộp / giá vốn**.

Số liệu ngày lẻ (7/30 ngày, kỳ liền trước) có chi tiết cho 180 ngày gần nhất và cùng kỳ năm trước của 30 ngày gần nhất / tháng đang dở; các kỳ khác tính theo tháng trọn vẹn.

Các trang:

| Nhóm | Trang | Nội dung |
|---|---|---|
| Báo cáo | **Tổng quan** (Doanh thu, Nhóm hàng & khu vực, Cơ cấu, Sản phẩm) | Điểm nhấn, thẻ KPI, biểu đồ doanh thu, nhóm hàng (xổ ra hãng), phân khúc giá (xổ ra hãng), khu vực, cơ cấu doanh thu & laptop (gaming, AI, chip, RAM), bảng sản phẩm |
| Phân tích | **Theo miền** | Chọn miền ở ô "Miền" cạnh ô "Hãng" (tick được nhiều miền, có ô tìm, nút "Bỏ chọn (tất cả)" / "Xong"; không chọn = toàn quốc) hoặc bấm vào miền trên bản đồ để chọn / bỏ: KPI cộng gộp các miền đang chọn, so sánh các miền (bản đồ Việt Nam tô theo miền, không chia tỉnh, có đường kẻ ngăn miền; mọi miền hiện tên và %; Online là ô riêng; màu đậm dần theo thứ hạng tỷ trọng hoặc theo tăng giảm cùng kỳ), tỉnh/thành (chỉ tính siêu thị; đơn online là một dòng Online riêng, không cộng vào tỉnh của kho xuất), thương hiệu và nhóm hàng bán tốt (kèm tỷ trọng và so cùng kỳ), bảng tỷ trọng: mỗi miền chiếm bao nhiêu % của từng nhóm hàng toàn quốc (bấm nhóm xổ ra hãng); miền chỉ có 1 tỉnh (HCM) hiện thẻ "Điểm mạnh của miền" thay thẻ tỉnh, hitlist sản phẩm; cuối trang là phần siêu thị của miền: doanh thu TB mỗi siêu thị theo loại shop, top/bottom 20, siêu thị tăng/giảm mạnh nhất, danh sách siêu thị (chỉ tính bán tại siêu thị, không gồm đơn online). Vùng Online không có siêu thị |
| Phân tích | **Xu hướng & mùa vụ** | Doanh thu theo tháng các năm chồng lên nhau, doanh thu TB theo thứ, hệ số mùa vụ theo tháng, bản đồ nhiệt theo ngày |
| Phân tích | **Chuyên sâu nhóm hàng** | Bấm vào tên nhóm ở tiêu đề để chọn nhóm (Laptop, Máy in, Màn hình…). KPI của nhóm, tỷ trọng thương hiệu và doanh thu theo tháng, cơ cấu, kích thước màn hình (nếu có), giá bán TB theo thương hiệu, bảng sản phẩm của nhóm. Riêng Laptop có thêm tỷ trọng AI PC, Gaming, Phân khúc (Entry/Mid/Hi-End/Premium), Chip, RAM |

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

`thuMucChepThem` (tùy chọn): danh sách thư mục nhận thêm một bản HTML (+ PDF) sau mỗi lần cập nhật, ví dụ `["C:\\Users\\ten\\Dropbox\\Bao cao"]`; chép lỗi chỉ cảnh báo, không hỏng lượt cập nhật.

`taoPdf`: `true` để tạo thêm bản PDF (cần có Microsoft Edge hoặc Google Chrome trên máy), `false` để bỏ qua.

**Mục tiêu doanh thu (tùy chọn):** thêm `mucTieu` vào `cau-hinh.json` để thẻ Doanh thu hiện thanh tiến độ so với mục tiêu năm (xem ở kỳ "Từ đầu năm"). Số tính bằng đồng; có thể đặt cho tổng và từng nhóm hàng:

```json
"mucTieu": {
  "2026": { "Tất cả": 6500000000000, "Laptop": 5900000000000, "Máy in, Fax": 150000000000 }
}
```

Hoặc chỉ đặt tổng: `"mucTieu": { "2026": 6500000000000 }`.

**Theo dõi target theo Hãng / Nhóm hàng / Vùng** (mục "Theo dõi target" trang Tổng quan, tháng này và cả năm):
- `targetTheoDong`: đường dẫn file Excel target, để **ngoài repo**. Rỗng = tạm lấy target bằng thực tế cùng kỳ năm trước.
  Sheet đầu có các cột `Chiều` (Tổng / Hãng / Nhóm hàng / Vùng), `Dòng` (tên như trên dashboard; Tổng để trống), `Kỳ` (`2026` = cả năm, `2026-Q4` = quý, `2026-12` = tháng), `Doanh thu` (đồng), `Số lượng`. Dòng nào không có trong file thì dùng cùng kỳ năm trước.
- `tangTruongTarget`: khi dùng cùng kỳ năm trước, cộng thêm tỷ lệ này (0 = 100% cùng kỳ, 0.1 = cùng kỳ +10%).
- Ngưỡng kiểm thử dự báo, ngưỡng đèn: đầu file `scripts/theo_doi.py`.

(Trong file JSON, dấu `\` phải viết thành `\\`.)

### Hằng ngày

**Double-click `cap-nhat.bat`.** Script sẽ:

1. Đọc mọi file `.xlsx` / `.csv` trong thư mục dữ liệu. Chỉ đọc, không sửa, không chép, không di chuyển file gốc.
2. Cộng gộp số liệu. Tên khách hàng, IMEI và mã đơn **không** được đưa vào dashboard.
3. Tạo trong `thuMucKetQua` (rồi tự mở ra) file `Nganh-Hang-Laptop-IT.html` (tên cố định, mỗi lần cập nhật ghi đè bản trước).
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
- Máy chủ tự dựng lại (trễ ~1–2 phút) mỗi khi bot đổ số xuất file tạm trong ngày (`Dữ liệu thật\Trong ngày\trong-ngay_*.xlsx`) hoặc file tháng (`Cập nhật TSKB\xxx`). Ô **Hôm nay (tạm)** ở Tổng quan lấy file tạm mới nhất, so từng nhóm, hãng, vùng với mức thường của cùng thứ 4 tuần trước, cùng giờ (bỏ ngày cao nhất và thấp nhất); số tạm không cộng vào doanh thu, target hay dự báo.
- Máy chủ chạy **ẩn trong nền** (không có cửa sổ), link dùng được cho tới khi tắt máy hoặc chạy `tat-dashboard.bat`. Báo "can't reach this page" / "refused to connect" nghĩa là máy chủ chưa chạy: double-click `mo-dashboard.bat` lại. Double-click khi máy chủ đang chạy thì chỉ mở thêm tab, không chạy trùng.
- Thông báo của máy chủ và các lần cập nhật được ghi vào `thuMucKetQua\_bo-nho-tam\may-chu.log`.
- Chỉ mở được **trên máy này** (máy chủ chỉ nghe ở 127.0.0.1), máy khác trong mạng không vào được.
- http://localhost:8717/pdf mở bản PDF mới nhất.
- Mở file HTML bằng double-click hoặc gửi cho người khác thì **không** có nút cập nhật (nút chỉ hiện khi mở qua link localhost).
- Muốn máy chủ tự chạy khi bật máy (để link luôn mở được): bấm `Win + R`, gõ `shell:startup`, rồi đặt vào thư mục vừa mở một file `.vbs` (lưu dạng Unicode) gồm dòng `CreateObject("WScript.Shell").Run """<đường dẫn>\mo-dashboard.bat"" --khong-mo", 0, False`. Không dùng shortcut `.lnk` được nếu đường dẫn có chữ tiếng Việt có dấu. Muốn bỏ tự chạy thì xóa file `.vbs` đó.
- Bộ canh chung (tác vụ Windows **"Canh chung cac bot"**, `Claude\_canh_chung\`, thay task riêng cũ "Dashboard Laptop-IT - canh" đã tắt 03/12/2026) gọi `may_chu.py --canh` mỗi 10 phút: nếu máy chủ bị tắt giữa chừng thì bật lại chạy ẩn, đang chạy thì không làm gì (không ghi thêm vào log). Muốn bỏ: xoá mục Dashboard

Lỗi thường gặp:

| Thông báo | Cách xử lý |
|---|---|
| `Không mở được ... Hãy đóng file này trong Excel` | Đóng file Excel đó rồi chạy lại |
| `File ... thiếu cột: ...` | File mới bị đổi tên cột. Sửa tên cột cho khớp, hoặc báo người phát triển |
| `Chưa cài Python` | Cài Python, nhớ tích ô "Add python.exe to PATH" |

### Dữ liệu đầu vào cần có các cột

`Mã sản phẩm`, `Tên sản phẩm`, `Ngày xuất`, `Số lượng`, `Giá vốn`, `Hình thức xuất`, `Mã yêu cầu xuất`, `Khu vực trên BCNB`, `Ngành hàng`, `Nhóm hàng`, `Thương hiệu`, `CHIP`, `RAM`, `CHI TIẾT.AI`, `Online offline.Online/Offline`, `DOANH THU CUỐI`, `MÃ KHO`, `Kho xuất`, `TTLT.NHÓM SIÊU THỊ`, `Tỉnh/TP`, `SẢN PHẨM`, `SIZE`. Các cột khác được bỏ qua.

Cột không bắt buộc (thiếu thì bỏ qua): `VAT`, `CHI TIẾT.PHÂN KHÚC`.

Dòng có cột `Nhóm hàng` để trống **không được tính** vào dashboard (vd. các mã trạm sạc Ecoflow chưa được gán nhóm). Số dòng bị bỏ in ra khi cập nhật: "bỏ qua … dòng không có Nhóm hàng".

Khi script được nâng cấp để đọc thêm cột, lần chạy đầu tiên sau đó sẽ tự đọc lại toàn bộ file (khoảng 6 phút).

Cách tính:

- **Doanh thu** = tổng cột `DOANH THU CUỐI`
- **Giá bán TB** = doanh thu ÷ số lượng (lãi gộp / giá vốn không đưa vào dashboard)
- **Phân khúc giá**: theo giá **đã gồm VAT** của từng dòng = `Giá bán` × (1 + `VAT`%) (vd. 17.305.556 × 1,08). `Giá bán` trống thì dùng doanh thu ÷ số lượng
- **Laptop AI**: cột `CHI TIẾT.AI`; mọi giá trị trừ "Laptop thường" / "Non AI" được tính là laptop AI (AI Ready, RTX AI PC, Copilot+ PC…)
- **Phân khúc** (Entry / Mid / Hi-End / Premium): cột `CHI TIẾT.PHÂN KHÚC`, chỉ tính cho laptop
- **Tỷ trọng laptop gaming**: doanh thu laptop có `SẢN PHẨM` = Gaming ÷ doanh thu laptop
- **Số lượng** = tổng `Số lượng` (dòng âm là hàng trả lại, đã được trừ)
- **Số đơn** = số `Mã yêu cầu xuất` khác nhau có số lượng dương
- **Vùng Online**: đơn online (cột `Online/Offline` = Online, hoặc cột này trống mà `Hình thức xuất` có chữ "online") tách khỏi vùng của siêu thị xuất hàng, gom thành một khu vực riêng; các vùng còn lại không gồm đơn online. Bấm vào Vùng Online: xem theo tỉnh/thành của kho xuất. Số từng siêu thị (trang **Theo miền**, Tổng quan xem theo tỉnh) cũng không gồm đơn online; Tổng quan xem theo tỉnh có một dòng Online riêng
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

### Khóa file bằng ID + mật khẩu cho từng người

Khi có danh sách người xem, file gửi đi sẽ bị khóa: mở ra phải nhập đúng ID + mật khẩu mới xem được.

1. **Double-click `nguoi-xem.bat`** → chọn **2. Thêm người**, nhập ID (ví dụ `NV-An`), Enter để máy tự tạo mật khẩu (hoặc tự gõ). Màn hình hiện ID + mật khẩu: gửi cho người đó qua **tin nhắn riêng**, không gửi chung với file.
2. Chạy cập nhật (`cap-nhat.bat` hoặc nút **Cập nhật dữ liệu**). Kết quả trong `thuMucKetQua`:

| File | Gửi cho ai | Mở bằng |
|---|---|---|
| `Nganh-Hang-Laptop-IT.html` | **Tất cả** người xem (một file chung) | ID + mật khẩu của từng người |
| `Nganh-Hang-Laptop-IT.pdf` | **Tất cả** người xem (một file chung, cho iPhone) | **Mật khẩu PDF chung** (PDF không có ô nhập ID) |
| `_bo-nho-tam\xem-tren-may.html` và `.pdf` | **Không gửi ai** – bản không khóa cho link localhost trên máy này | – |

- **Mật khẩu PDF chung:** `nguoi-xem.bat` → **5** để đặt/đổi (Enter để máy tự tạo); **1** để xem lại. Nằm trong `cau-hinh.json` mục `matKhauPdf`. Nếu xóa mục này, mỗi người sẽ nhận một PDF riêng trong thư mục `PDF từng người\` (mật khẩu = mật khẩu của người đó).
- Số liệu trong file HTML được **mã hóa thật** (AES-256): không có mật khẩu thì mở mã nguồn cũng chỉ thấy chuỗi vô nghĩa. PDF khóa bằng AES-256.
- Xóa một người khỏi danh sách **không** chặn được họ mở PDF chung mới (họ vẫn biết mật khẩu PDF chung): muốn chặn thì đổi luôn mật khẩu PDF chung (**5**) và báo mật khẩu mới cho những người còn lại.
- **Xóa người** (`nguoi-xem.bat` → 4) rồi chạy cập nhật: từ file mới, người đó không mở được nữa. File cũ đã gửi thì họ vẫn mở được bằng mật khẩu cũ. Lộ mật khẩu: dùng **3. Đổi mật khẩu** rồi gửi lại file mới.
- Không biết được ai đã mở file (file chạy trên máy người nhận, không báo về).
- ID không phân biệt hoa/thường; mật khẩu có phân biệt. Trình duyệt nhớ ID lần trước, không nhớ mật khẩu (trừ khi người dùng tự lưu).
- Danh sách ID + mật khẩu nằm trong `cau-hinh.json` trên máy này (không lên GitHub). Xóa hết người xem thì file trở lại không khóa.
- Cần thư viện `cryptography` và `pypdf` (các file `.bat` tự cài nếu thiếu).
- Mở file có khóa cần Chrome/Edge/Safari bản mới. Đã thử trên Chrome/Edge máy tính; chưa thử trên điện thoại Android.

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

### Tự động push cuối tuần

Tác vụ Windows **"Dashboard Laptop-IT - push cuoi tuan"** chạy `scripts/tu_dong_push.py` vào **Chủ Nhật lúc 10:00** (máy tắt lúc đó thì chạy ngay khi bật máy). Script chỉ commit + push khi **mọi** điều kiện đều đạt, sai một điều là dừng, không push gì:

1. Đúng repo `Laptop-IT/11717-dashboard`, nhánh `main`, tên/email commit là Laptop-IT + email ẩn.
2. Chỉ có file trong danh sách cho phép (mã nguồn, hướng dẫn, dữ liệu mẫu); có file lạ là dừng.
3. `kiem_tra_bao_mat.py` đạt và đã so được với dữ liệu thật.
4. Phần thay đổi không chứa email cá nhân, tên tài khoản cũ, đường dẫn trên máy.
5. GitHub không có commit mới hơn máy (không bao giờ ghi đè / force push).

Kết quả mỗi lần chạy ghi ở `thuMucKetQua\_bo-nho-tam\tu-dong-push.log`. Chạy thử (không push): `python -I scripts/tu_dong_push.py --thu`. Tắt tự động push: mở **Task Scheduler**, xóa hoặc tắt (Disable) tác vụ trên.

### Kiểm chứng số liệu (đo lường – đối chiếu)

Không tin con số chỉ vì dashboard hiện ra. Có 3 lớp kiểm chứng:

1. **Mỗi lần cập nhật dữ liệu** – kiểm tra nhanh tự động: cộng chéo (tổng theo ngày = tổng theo nhóm hàng), ngày không có doanh thu trong 60 ngày gần nhất, phân loại sản phẩm chưa chắc chắn. Có vấn đề thì dashboard hiện dòng **"Cần kiểm tra"** đỏ ở đầu trang.
2. **Tối Chủ nhật 20:00** – tác vụ Windows **"Dashboard Laptop-IT - doi chieu toi Chu nhat"** chạy `scripts/doi_chieu.py --cap-nhat`: đọc thẳng file Excel gốc bằng **code riêng** (không dùng chung với dashboard), tự cộng lại ~280 chỉ số (doanh thu, số lượng, trả góp, online, nhóm hàng, khu vực, khoảng giá, chip, Laptop AI, gaming, phân khúc, card đồ họa; 3 kỳ: từ đầu năm / 30 ngày / 7 ngày, so cùng kỳ năm trước; kèm kỳ liền kề 30 ngày / 7 ngày trước đó — dùng trong bảng chi tiết nhóm hàng, khu vực) và so với số dashboard tính ra, rồi cập nhật dashboard. Kết quả: `thuMucKetQua\doi-chieu\bao-cao-<ngày>.txt` (từng dòng ĐẠT / LỆCH). Dashboard hiện **"✓ Đã đối chiếu dữ liệu gốc …: khớp N/N chỉ số"**; có chỉ số lệch thì hiện cảnh báo đỏ; quá 8 ngày chưa đối chiếu thì hiện "Chưa đối chiếu tuần này". Chạy tay: `python -I scripts/doi_chieu.py` (khoảng 6 phút).
3. **Tối Chủ nhật 21:30 mỗi tuần** – lịch Claude **"Review tuần Dashboard Laptop-IT"** (sau bước đối chiếu 20:00): đọc kết quả đối chiếu, đọc lại toàn bộ câu chữ trên dashboard như sếp đọc, tra cứu sản phẩm mới chưa rõ loại (`thuMucKetQua\phan-loai\kiem-tra-phan-loai.csv`), xem các bất thường (siêu thị / nhóm hàng tăng đột biến, nhãn sai trong file nguồn) và làm ít nhất một cải tiến có kiểm chứng. Báo cáo: `thuMucKetQua\review\<ngày>.md`. Lịch này không commit, không push.

---

## 7. Cấu trúc thư mục

```
├─ src/                    Mã nguồn bản React
├─ public/data/            du-lieu-mau.json – dữ liệu mẫu cho bản React
├─ html/dashboard.html     Mẫu bản HTML một file (chưa có dữ liệu)
├─ demo/dashboard-mau.html Bản HTML một file với dữ liệu mẫu
├─ du-lieu-mau/            File CSV mẫu (số liệu giả, cùng 50 cột như dữ liệu thật)
├─ scripts/
│   ├─ xu_ly_du_lieu.py    Chạy cập nhật: đọc → tổng hợp → JSON + HTML (+ việc nền)
│   ├─ xu_ly_doc_nguon.py  Đọc Excel/CSV, ghép file tháng, bộ nhớ đệm
│   ├─ xu_ly_tinh_toan.py  Số liệu tổng hợp cho dashboard
│   ├─ may_chu.py          Máy chủ trên máy này cho link cố định + nút cập nhật
│   ├─ khoa_du_lieu.py     Khóa HTML/PDF bằng ID + mật khẩu từng người
│   ├─ nguoi_xem.py        Quản lý danh sách người xem trong cau-hinh.json
│   ├─ tao_du_lieu_mau.py  Sinh dữ liệu mẫu giả
│   └─ kiem_tra_bao_mat.py Kiểm tra không có dữ liệu thật trước khi push
├─ cap-nhat.bat            Double-click để cập nhật dashboard thật
├─ mo-dashboard.bat        Double-click để mở link cố định http://localhost:8717 (có nút cập nhật)
├─ tat-dashboard.bat       Tắt máy chủ chạy ẩn của link trên
├─ nguoi-xem.bat           Thêm / xóa / đổi mật khẩu người xem file có khóa
└─ cau-hinh.example.json   Mẫu file cấu hình (copy thành cau-hinh.json)
```

## 8. GitHub Pages (tùy chọn)

Chỉ dùng để chạy **bản demo với dữ liệu mẫu**: chạy `npm run build`, rồi đưa thư mục `dist/` lên GitHub Pages (ví dụ qua GitHub Actions). Tuyệt đối không đưa file dashboard thật lên Pages.

## Ghi chú

Bố cục giao diện tham khảo từ [shadcn-admin](https://github.com/satnaing/shadcn-admin) (MIT) theo phong cách shadcn/ui. Mã nguồn trong repo này được viết mới, không sao chép mã của template.
